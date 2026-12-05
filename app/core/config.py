from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "CountryIQ AI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    COUNTRY_API_BASE_URL: str = "https://api.restcountries.com/countries/v5"
    COUNTRY_API_KEY: str | None = None
    COUNTRY_API_TIMEOUT: float = 10.0

    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = "gemini-3.5-flash-lite"
    LLM_TEMPERATURE: float = 0.0
    LLM_API_KEY: str | None = None

    MAX_QUERY_LENGTH: int = 500

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
