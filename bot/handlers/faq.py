import logging
from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.services.ai import get_ai_response
from bot.keyboards.reply import main_menu_keyboard
from bot.database.crud import get_services

logger = logging.getLogger(__name__)
router = Router()


class FAQStates(StatesGroup):
    waiting_for_question = State()


@router.message(F.text == "❓ Частые вопросы")
async def start_faq(message: Message, state: FSMContext):
    await state.set_state(FAQStates.waiting_for_question)
    await message.answer(
        "❓ <b>Частые вопросы</b>\n\n"
        "Задайте любой вопрос о наших услугах, и я постараюсь помочь!\n\n"
        "Например:\n"
        "• Сколько длится маникюр?\n"
        "• Какие есть виды окрашивания?\n"
        "• Можно ли прийти без записи?\n\n"
        "<i>Отправьте /cancel для выхода</i>",
        parse_mode="HTML",
    )


@router.message(FAQStates.waiting_for_question, F.text == "/cancel")
async def cancel_faq(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Возвращаемся в меню.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(FAQStates.waiting_for_question)
async def process_question(message: Message, state: FSMContext):
    # Validate input and clear state on error
    if not message.text:
        await state.clear()
        await message.answer(
            "Пожалуйста, отправьте текстовое сообщение.",
            reply_markup=main_menu_keyboard(),
        )
        return

    if not message.bot:
        logger.error("Bot instance not available in FAQ handler")
        await state.clear()
        await message.answer(
            "Произошла ошибка. Попробуйте позже.",
            reply_markup=main_menu_keyboard(),
        )
        return

    # Check if it's a menu button press - exit FAQ mode
    menu_buttons = ["📅 Записаться", "📋 Услуги", "❓ Частые вопросы",
                    "📍 Контакты", "💬 Написать нам", "📖 Мои записи"]
    if message.text in menu_buttons:
        await state.clear()
        return  # Let other handlers process this

    try:
        # Show typing
        await message.bot.send_chat_action(message.chat.id, "typing")

        # Get services for context
        services = await get_services()
        services_info = "\n".join(
            f"- {s['name']}: {s['price']}₽, {s['duration_minutes']} мин"
            for s in services
        )

        answer = await get_ai_response(
            question=message.text,
            services_info=services_info,
        )

        await message.answer(
            f"💡 {answer}\n\n"
            "<i>Задайте ещё вопрос или отправьте /cancel для выхода</i>",
            parse_mode="HTML",
        )

    except Exception as e:
        logger.error(f"Error processing FAQ question: {e}")
        await message.answer(
            "Произошла ошибка при обработке вопроса. Попробуйте позже.\n\n"
            "<i>Отправьте /cancel для выхода</i>",
            parse_mode="HTML",
        )
