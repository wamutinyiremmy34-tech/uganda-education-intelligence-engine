"""
Application settings loaded from environment variables via Pydantic Settings.
All values can be overridden via a .env file or real environment variables.
"""

from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LLMProvider(StrEnum):
    GEMMA = "gemma"
    OPENAI = "openai"       # reserved for future providers
    ANTHROPIC = "anthropic"


class Settings(BaseSettings):
    """
    Central application configuration.

    Precedence (highest → lowest):
      1. Real environment variables
      2. .env file in the current working directory
      3. Default values declared below
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ────────────────────────────────────────────────────────────
    APP_NAME: str = "Uganda Education Intelligence Engine"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Environment = Environment.DEVELOPMENT
    DEBUG: bool = False

    # ── LLM ───────────────────────────────────────────────────────────────────
    LLM_PROVIDER: LLMProvider = LLMProvider.GEMMA
    GEMMA_API_KEY: str = ""
    GEMMA_MODEL: str = "gemma-2-9b-it"
    GEMMA_API_BASE_URL: str = "https://generativelanguage.googleapis.com"
    GEMMA_TIMEOUT_SECONDS: float = 30.0
    GEMMA_MAX_RETRIES: int = 3

    # ── Retrieval ─────────────────────────────────────────────────────────────
    EMBEDDING_MODEL_NAME: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_CACHE_SIZE: int = 1024
    CHROMA_PERSIST_DIRECTORY: str = "./data/chroma"
    KNOWLEDGE_REPOSITORY_DIRECTORY: str = "./data/knowledge"

    # ── Knowledge Acquisition ─────────────────────────────────────────────────
    UPLOADS_DIRECTORY: str = "./data/uploads"

    # ── Logging ────────────────────────────────────────────────────────────────
    LOG_LEVEL: LogLevel = LogLevel.INFO

    # ── Server ────────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── Derived helpers ───────────────────────────────────────────────────────
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == Environment.PRODUCTION

    @property
    def is_debug(self) -> bool:
        return self.DEBUG or self.ENVIRONMENT == Environment.DEVELOPMENT


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached Settings singleton.
    Call ``get_settings.cache_clear()`` in tests to reset between test runs.
    """
    return Settings()
