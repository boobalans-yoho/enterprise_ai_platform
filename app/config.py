
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Enterprise AI Customer Intelligence Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True

    API_KEY: str = "change-this-api-key"

    DATABASE_URL: str = "postgresql+psycopg://postgres:password@localhost:5432/enterprise_ai_db"

    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "nvidia/nemotron-3.5-lightning:free"

    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    MAX_AGENT_ITERATIONS: int = 15
    MAX_RUN_TOKENS: int = 10000
    MAX_RUN_COST_USD: float = 1.0
    RATE_LIMIT_PER_MINUTE: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
