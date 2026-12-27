from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    MONGO_URI: str
    MONGO_DB_NAME: str = "greedy_router"
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL_SECONDS: int = 3600

    GEMINI_API_KEY: str = ""
    CHEAP_MODEL: str = "gemini/gemini-3.5-flash-lite"
    STRONG_MODEL: str = "gemini/gemini-3.5-flash-lite"
    FALLBACK_MODEL: str = "gemini/gemini-3.5-flash-lite"

    MAX_RETRIES: int = 2
    LATENCY_BUDGET_MS: int = 5000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()