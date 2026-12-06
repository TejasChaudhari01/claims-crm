from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    secret_key: str = "dev-secret-change-me"
    access_token_expire_minutes: int = 480
    database_url: str = "sqlite:///./claims_crm.db"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "llama3.1"
    llm_api_key: str = "not-needed-for-local"
    cors_origins: str = "http://127.0.0.1:48217,http://localhost:48217"


@lru_cache
def get_settings() -> Settings:
    return Settings()
