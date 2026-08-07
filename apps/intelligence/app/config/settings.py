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
    HUGGINGFACE = "huggingface"


# Development-only default. Never relied upon in staging/production — see
# ``Settings.validate_for_production()``, which requires an explicit,
# non-wildcard allow-list before the app is considered production-ready.
_DEFAULT_DEV_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"

# Development-only default. Points at a local SQLite file so `uvicorn
# app.main:app` works out of the box with zero setup — never used in
# production, where ``DATABASE_URL`` must point at a real Postgres instance
# (validated by ``Settings.validate_for_production()``).
_DEFAULT_DEV_DATABASE_URL = "sqlite:///./data/app.db"

# Minimum acceptable length for SECRET_KEY in production. 32 bytes is the
# usual floor for an HS256 signing secret; shorter keys are brute-forceable.
_MIN_SECRET_KEY_LENGTH = 32


class Settings(BaseSettings):
    """
    Central application configuration.

    Precedence (highest → lowest):
      1. Real environment variables
      2. .env file in the current working directory
      3. Default values declared below

    Every field has a safe, working default so the app boots in development
    and in tests with zero configuration (mirrors the existing
    ``GEMMA_API_KEY`` placeholder-mode precedent). Production readiness is a
    *separate*, explicit check — see ``validate_for_production()`` — rather
    than baked into field defaults, so this class stays freely instantiable
    everywhere (tests, scripts, dev) without every caller needing to supply
    production-grade secrets.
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
    GEMMA_MODEL: str = "gemini-2.0-flash"
    GEMMA_API_BASE_URL: str = "https://generativelanguage.googleapis.com"
    GEMMA_TIMEOUT_SECONDS: float = 60.0
    GEMMA_MAX_RETRIES: int = 3

    # ── HuggingFace LLM (used when LLM_PROVIDER=huggingface) ──────────────────
    # HF_TOKEN: HuggingFace API token — required in production when the
    # HuggingFace provider is selected. Get one at https://huggingface.co/settings/tokens
    # Use a token with at least "read" scope for serverless inference.
    HF_TOKEN: str = ""
    # Default model: Qwen3-8B-Instruct — a strong instruction-following model
    # suited to RAG-grounded educational tutoring over the Uganda curriculum.
    HF_MODEL: str = "Qwen/Qwen3-8B-Instruct"
    # Base URL for the HuggingFace Inference API. The default points at the
    # hosted serverless inference endpoint. Override to point at a
    # self-hosted TGI/vLLM server or a HuggingFace Inference Endpoint.
    HF_API_URL: str = "https://api-inference.huggingface.co"
    HF_TIMEOUT_SECONDS: float = 60.0
    HF_MAX_RETRIES: int = 3

    # ── Retrieval ─────────────────────────────────────────────────────────────
    EMBEDDING_MODEL_NAME: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_CACHE_SIZE: int = 1024
    CHROMA_PERSIST_DIRECTORY: str = "./data/chroma"
    KNOWLEDGE_REPOSITORY_DIRECTORY: str = "./data/knowledge"

    # ── Knowledge Acquisition ─────────────────────────────────────────────────
    UPLOADS_DIRECTORY: str = "./data/uploads"

    # ── Bulk JSON Import ──────────────────────────────────────────────────────
    # Hard cap on files/ZIP-entries handled by the synchronous
    # POST /knowledge/import-json endpoint per request — larger imports use
    # scripts/import_json_knowledge.py instead, which has no such cap.
    MAX_IMPORT_FILES_PER_REQUEST: int = 500
    # Resource-exhaustion guards for ZIP archives submitted to the endpoint
    # or the CLI — protect against zip bombs / oversized uploads.
    MAX_IMPORT_ZIP_UNCOMPRESSED_BYTES: int = 500 * 1024 * 1024
    MAX_IMPORT_FILE_UNCOMPRESSED_BYTES: int = 5 * 1024 * 1024
    MAX_IMPORT_ZIP_ENTRY_COUNT: int = 20_000
    # How many CKOs are embedded/indexed per round-trip to the embedding
    # model and ChromaDB during a bulk import.
    IMPORT_EMBEDDING_BATCH_SIZE: int = 100
    # Whole-repository content-hash duplicate scan (see
    # ``app.knowledge.bulk_import.duplicate_index.DuplicateIndex``) — off by
    # default (an in-batch/id-only check is much cheaper at scale). Exposed
    # as a live setting (read by GET /knowledge/settings) rather than a
    # hardcoded constructor default, so operators can see and reason about
    # which duplicate-detection mode is actually active.
    IMPORT_DEEP_DUPLICATE_SCAN: bool = False

    # ── Logging ────────────────────────────────────────────────────────────────
    LOG_LEVEL: LogLevel = LogLevel.INFO

    # ── Server ────────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    # Number of uvicorn worker processes for the production start command
    # (see docker-entrypoint.sh / railway.json). Not read by the app itself.
    WEB_CONCURRENCY: int = 2

    # ── Database ──────────────────────────────────────────────────────────────
    # SQLAlchemy connection URL. Defaults to a local SQLite file in
    # development so the app boots with zero setup; production MUST set a
    # real ``postgresql+psycopg://...`` URL (enforced by
    # ``validate_for_production()``).
    DATABASE_URL: str = _DEFAULT_DEV_DATABASE_URL
    # Emit SQLAlchemy engine SQL statements to the log — dev/debug only.
    DATABASE_ECHO: bool = False

    # ── Authentication (JWT) ──────────────────────────────────────────────────
    # HMAC signing secret for access/refresh tokens. Empty by default so the
    # app still boots in dev/test (a random per-process key is generated on
    # first use in that case — see ``app.auth.security.jwt``); production
    # MUST set a real, stable secret (enforced by
    # ``validate_for_production()``) — a per-process random key would
    # invalidate every issued token on every restart/redeploy.
    SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # First Super Administrator account, created idempotently at startup if
    # both are set and no super admin exists yet (see
    # ``app.auth.services.bootstrap``). Optional — a fresh dev environment
    # can run without either set; production should set both once, then may
    # leave them in place (bootstrap is idempotent — a second run is a
    # no-op) or unset them after the first successful deploy.
    SUPERADMIN_EMAIL: str = ""
    SUPERADMIN_PASSWORD: str = ""

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Comma-separated list of allowed browser origins, e.g.
    # "https://app.example.com,https://admin.example.com". Empty in
    # development falls back to the local Next.js dev server origins (see
    # ``cors_origins`` below); empty in production is a startup error —
    # there is no wildcard fallback, since ``allow_credentials=True`` and a
    # wildcard origin must never be combined (browsers reject it, and it
    # would defeat the purpose of an allow-list).
    CORS_ALLOWED_ORIGINS: str = ""

    # ── Rate limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_ENABLED: bool = True
    # slowapi/limits syntax: "<count>/<second|minute|hour|day>".
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_AUTH: str = "5/minute"
    RATE_LIMIT_AI: str = "20/minute"
    RATE_LIMIT_UPLOAD: str = "10/minute"
    RATE_LIMIT_IMPORT: str = "3/minute"

    # ── Supabase ────────────────────────────────────────────────────────────────
    # Project URL (e.g. "https://ghervrzmjqbotltmtsqe.supabase.co") — used
    # by Supabase Storage for uploading curriculum files, generating signed
    # URLs, and other server-side Supabase API calls. Leave empty in local
    # dev if you don't need Supabase features.
    SUPABASE_URL: str = ""

    # service_role key — required for server-side Supabase operations
    # (bucket management, admin reads). Never expose this to the browser.
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # anon/public key — safe to expose; used when routing through
    # the backend with RLS policies applied.
    SUPABASE_ANON_KEY: str = ""

    # ── Derived helpers ───────────────────────────────────────────────────────
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == Environment.PRODUCTION

    @property
    def is_staging(self) -> bool:
        return self.ENVIRONMENT == Environment.STAGING

    @property
    def is_debug(self) -> bool:
        return self.DEBUG or self.ENVIRONMENT == Environment.DEVELOPMENT

    @property
    def cors_origins(self) -> list[str]:
        """
        The resolved CORS allow-list for ``CORSMiddleware``.

        Explicit ``CORS_ALLOWED_ORIGINS`` always wins. If unset: development
        falls back to the local Next.js dev server origins; production
        resolves to an empty list (rejected by ``validate_for_production()``
        before the app is allowed to serve traffic — see ``app/main.py``).
        Never returns ``["*"]``: this app always sends
        ``allow_credentials=True`` (needed for the ``Authorization`` header
        on cross-origin requests), and a wildcard origin combined with
        credentials is both browser-rejected and unsafe.
        """
        if self.CORS_ALLOWED_ORIGINS.strip():
            return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]
        if self.is_production:
            return []
        return _DEFAULT_DEV_CORS_ORIGINS.split(",")

    def validate_for_production(self) -> list[str]:
        """
        Return every reason this configuration is unsafe to run in
        production, or an empty list if it's clean.

        Deliberately a pure function (no side effects, no raising) so it can
        be unit-tested exhaustively; ``app.config.validation.
        validate_settings_or_raise`` is the fail-loud wrapper actually
        called from application startup.
        """
        if not self.is_production:
            return []

        problems: list[str] = []

        if not self.SECRET_KEY:
            problems.append("SECRET_KEY is not set — required to sign JWTs in production.")
        elif len(self.SECRET_KEY) < _MIN_SECRET_KEY_LENGTH:
            problems.append(f"SECRET_KEY is shorter than {_MIN_SECRET_KEY_LENGTH} characters — too weak for production.")

        if not self.DATABASE_URL or self.DATABASE_URL.startswith("sqlite"):
            problems.append(
                "DATABASE_URL is not set to a real database — SQLite is a development-only default. "
                "For Supabase PostgreSQL use: postgresql+psycopg://postgres:[password]@db.[ref].supabase.co:5432/postgres"
            )

        # Only require GEMMA_API_KEY when Gemma is the active provider.
        if self.LLM_PROVIDER == LLMProvider.GEMMA and not self.GEMMA_API_KEY:
            problems.append(
                "GEMMA_API_KEY is not set — LLM_PROVIDER=gemma requires a Google AI Studio key "
                "in production. Get one at https://aistudio.google.com/app/apikey"
            )

        # Only require HF_TOKEN when HuggingFace is the active provider.
        if self.LLM_PROVIDER == LLMProvider.HUGGINGFACE and not self.HF_TOKEN:
            problems.append(
                "HF_TOKEN is not set — LLM_PROVIDER=huggingface requires a HuggingFace "
                "API token in production. Get one at https://huggingface.co/settings/tokens"
            )

        # ── Provider-specific credential checks ───────────────────────────
        # Only validate the credential for the *active* provider — having
        # an unused provider's key absent is not a problem.
        if self.LLM_PROVIDER == LLMProvider.GEMMA and not self.GEMMA_API_KEY:
            # Already caught above — no duplicate entry needed.
            pass

        if not self.CORS_ALLOWED_ORIGINS.strip():
            problems.append("CORS_ALLOWED_ORIGINS is not set — no browser client would be able to call this API.")
        elif "*" in self.cors_origins:
            problems.append("CORS_ALLOWED_ORIGINS must not include '*' — credentials and wildcard origins never mix.")

        if self.DEBUG:
            problems.append("DEBUG is true — must be false in production (exposes /docs, /redoc, /openapi.json).")

        return problems


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached Settings singleton.
    Call ``get_settings.cache_clear()`` in tests to reset between test runs.
    """
    return Settings()
