"""Application configuration from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # API Keys
    cerebras_api_key: str
    openai_api_key: str

    # Database
    database_url: str = (
        "postgresql+asyncpg://dc411:dc411_dev_password@localhost:5432/dc411"
    )

    # Application
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    # LLM Configuration
    cerebras_base_url: str = "https://api.cerebras.ai/v1"
    cerebras_model: str = "zai-glm-4.6"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536

    # RAG Configuration
    max_context_chunks: int = 10
    chunk_size: int = 512
    chunk_overlap: int = 50

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

