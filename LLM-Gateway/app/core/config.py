
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "LLM Gateway"

    OLLAMA_BASE_URL: str = "http://localhost:11434"

    PRIMARY_MODEL: str = "qwen3:1.7b"

    FALLBACK_MODEL: str = "llama3.2:1b"

    SECONDARY_FALLBACK_MODEL: str = "llama3.2:3b"

    REQUEST_TIMEOUT: int = 60

    MAX_RETRIES: int = 1

    CIRCUIT_FAILURE_THRESHOLD: int = 2

    CIRCUIT_RECOVERY_TIMEOUT: int = 30

    API_KEY: str = "change-this-local-key"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
