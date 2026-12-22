from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_api_key: str
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"

    groq_api_key: str
    stt_model: str = "whisper-large-v3-turbo"


@lru_cache
def get_settings() -> Settings:
    return Settings()