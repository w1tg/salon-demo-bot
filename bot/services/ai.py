from openai import AsyncOpenAI

from bot.config import get_settings

settings = get_settings()
client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    base_url=settings.openai_base_url,
)

SYSTEM_PROMPT = """Ты — вежливый AI-ассистент салона красоты. Отвечай на вопросы клиентов кратко и по делу.

Информация о салоне:
- Название: {business_name}
- Адрес: {business_address}
- Телефон: {business_phone}
- Время работы: {business_hours}

Доступные услуги:
{services_info}

Правила:
1. Отвечай кратко, 1-3 предложения
2. Если вопрос не про салон — вежливо предложи связаться с администратором
3. Если не знаешь точный ответ — честно скажи и предложи позвонить
4. Не выдумывай информацию
5. Используй дружелюбный тон
"""


async def get_ai_response(question: str, services_info: str) -> str:
    try:
        system = SYSTEM_PROMPT.format(
            business_name=settings.business_name,
            business_address=settings.business_address,
            business_phone=settings.business_phone,
            business_hours=settings.business_hours,
            services_info=services_info,
        )

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
            max_tokens=300,
            temperature=0.7,
        )

        content = response.choices[0].message.content
        return content.strip() if content else "Не удалось получить ответ."

    except Exception:
        return (
            "Извините, сейчас не могу ответить на этот вопрос. "
            f"Пожалуйста, позвоните нам: {settings.business_phone}"
        )
