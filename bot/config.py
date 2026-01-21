from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    bot_token: str
    openai_api_key: str
    openai_base_url: str = "https://api.openai.com/v1"
    admin_id: int

    # Business info
    business_name: str = "Demo Салон"
    business_address: str = "ул. Примерная, 42"
    business_phone: str = "+7 999 123-45-67"
    business_hours: str = "Пн-Сб 10:00-21:00"
    business_instagram: str = ""
    business_lat: float = 55.7558
    business_lon: float = 37.6173

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
