"""
Application configuration using Pydantic Settings.
All sensitive values loaded from environment variables or Vault.
"""
from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator, AnyHttpUrl


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ───────────────────────────────────────────────
    APP_NAME: str = "AI Trading Intelligence"
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    APP_SECRET_KEY: str
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    # ── Database ──────────────────────────────────────────
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40
    DATABASE_ECHO: bool = False

    # ── Redis ─────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 300

    # ── Kafka ─────────────────────────────────────────────
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_CONSUMER_GROUP: str = "ai-trading-consumers"

    # ── JWT ───────────────────────────────────────────────
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── OAuth2 ────────────────────────────────────────────
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None

    # ── Stripe ────────────────────────────────────────────
    STRIPE_SECRET_KEY: str = ""
    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_FREE_PRICE_ID: str = ""
    STRIPE_PRO_PRICE_ID: str = ""
    STRIPE_ELITE_PRICE_ID: str = ""

    # ── Market Data ───────────────────────────────────────
    ALPHA_VANTAGE_API_KEY: str = ""
    POLYGON_API_KEY: str = ""
    FINNHUB_API_KEY: str = ""
    TWELVE_DATA_API_KEY: str = ""
    BINANCE_API_KEY: str = ""
    BINANCE_SECRET_KEY: str = ""

    # ── News & Sentiment ─────────────────────────────────
    NEWS_API_KEY: str = ""
    REDDIT_CLIENT_ID: str = ""
    REDDIT_CLIENT_SECRET: str = ""
    TWITTER_BEARER_TOKEN: str = ""

    # ── Macro Data ────────────────────────────────────────
    FRED_API_KEY: str = ""

    # ── AI/ML ─────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    HUGGINGFACE_TOKEN: str = ""
    MODEL_REGISTRY_PATH: str = "/models"
    FINBERT_MODEL_PATH: str = "ProsusAI/finbert"

    # ── Email ─────────────────────────────────────────────
    SENDGRID_API_KEY: str = ""
    EMAIL_FROM: str = "noreply@aitrading.io"
    TELEGRAM_BOT_TOKEN: str = ""
    DISCORD_WEBHOOK_URL: str = ""

    # ── Security ─────────────────────────────────────────
    ENCRYPTION_KEY: str = ""
    BCRYPT_ROUNDS: int = 12
    MFA_ISSUER: str = "AITrading"
    SESSION_TIMEOUT_MINUTES: int = 60
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 15

    # ── AWS ───────────────────────────────────────────────
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: str = "ai-trading-data"

    # ── Celery ────────────────────────────────────────────
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # ── Sentry ────────────────────────────────────────────
    SENTRY_DSN: str = ""

    # ── Feature Flags ─────────────────────────────────────
    ENABLE_BROKER_EXECUTION: bool = False   # NEVER enabled by default
    ENABLE_AUTO_TRADING: bool = False        # NEVER enabled by default
    REQUIRE_HUMAN_APPROVAL: bool = True      # Always required

    # ── Rate Limiting ─────────────────────────────────────
    RATE_LIMIT_FREE: int = 100      # requests per hour
    RATE_LIMIT_PRO: int = 1000
    RATE_LIMIT_ELITE: int = 10000

    # ── Signal Limits per day ─────────────────────────────
    SIGNALS_LIMIT_FREE: int = 5
    SIGNALS_LIMIT_PRO: int = 50
    SIGNALS_LIMIT_ELITE: int = 999999


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
