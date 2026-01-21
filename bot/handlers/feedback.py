import logging
from aiogram import Router, F, Bot
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.database.crud import save_feedback
from bot.keyboards.reply import main_menu_keyboard
from bot.config import get_settings

logger = logging.getLogger(__name__)
router = Router()
settings = get_settings()


class FeedbackStates(StatesGroup):
    waiting_for_message = State()


@router.message(F.text == "💬 Написать нам")
async def start_feedback(message: Message, state: FSMContext):
    await state.set_state(FeedbackStates.waiting_for_message)
    await message.answer(
        "💬 <b>Обратная связь</b>\n\n"
        "Напишите ваш вопрос или предложение.\n"
        "Мы ответим в ближайшее время!\n\n"
        "<i>Отправьте /cancel для отмены</i>",
        parse_mode="HTML",
    )


@router.message(FeedbackStates.waiting_for_message, F.text == "/cancel")
async def cancel_feedback(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Отменено. Возвращаемся в меню.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(FeedbackStates.waiting_for_message)
async def process_feedback(message: Message, state: FSMContext, bot: Bot):
    # Validate input
    if not message.from_user:
        await state.clear()
        await message.answer(
            "Произошла ошибка. Попробуйте позже.",
            reply_markup=main_menu_keyboard(),
        )
        return

    if not message.text:
        await message.answer(
            "Пожалуйста, отправьте текстовое сообщение.\n\n"
            "<i>Отправьте /cancel для отмены</i>",
            parse_mode="HTML",
        )
        return

    # Check if it's a menu button press - exit feedback mode
    menu_buttons = ["📅 Записаться", "📋 Услуги", "❓ Частые вопросы",
                    "📍 Контакты", "💬 Написать нам", "📖 Мои записи"]
    if message.text in menu_buttons:
        await state.clear()
        return  # Let other handlers process this

    user = message.from_user
    user_name = user.full_name or user.username or str(user.id)

    try:
        await save_feedback(
            user_id=user.id,
            user_name=user_name,
            message=message.text,
        )

        await state.clear()
        await message.answer(
            "✅ <b>Сообщение отправлено!</b>\n\n"
            "Спасибо за обращение. Мы ответим вам в ближайшее время.",
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )

        # Notify admin
        try:
            await bot.send_message(
                settings.admin_id,
                f"💬 <b>Новое сообщение</b>\n\n"
                f"👤 От: {user_name} (@{user.username or 'нет'})\n"
                f"🆔 ID: {user.id}\n\n"
                f"📝 Сообщение:\n{message.text}",
                parse_mode="HTML",
            )
        except Exception as e:
            logger.warning(f"Failed to notify admin about feedback: {e}")

        logger.info(f"Feedback saved from user {user.id}")

    except Exception as e:
        logger.error(f"Error saving feedback: {e}")
        await message.answer(
            "Произошла ошибка при сохранении сообщения. Попробуйте позже.\n\n"
            "<i>Отправьте /cancel для отмены</i>",
            parse_mode="HTML",
        )
