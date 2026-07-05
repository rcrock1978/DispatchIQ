"""Application configuration loaded from environment variables.

Lives in infrastructure/ because it depends on pydantic-settings (a framework concern).
"""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://dispatchiq:dispatchiq@localhost:5432/dispatchiq"
    redis_url: str = "redis://localhost:6379/0"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    mapbox_token: str = "pk.test.replace_me"

    twilio_account_sid: str = "ACtest"
    twilio_auth_token: str = "test_token"
    twilio_from_number: str = "+15555550100"

    sendgrid_api_key: str = "SG.test"
    sendgrid_from_email: str = "dispatch@example.com"

    jwt_private_key_path: str = "./keys/jwt_private.pem"
    jwt_public_key_path: str = "./keys/jwt_public.pem"
    jwt_issuer: str = "dispatchiq"
    jwt_audience: str = "dispatchiq-api"
    jwt_access_token_ttl_seconds: int = 3600

    webhook_secret_default: str = "replace_me"
    log_level: str = "INFO"
    env: str = "development"

    mapbox_matrix_cache_ttl_seconds: int = 300
    mapbox_directions_cache_ttl_seconds: int = 60
    mapbox_geocoding_cache_ttl_seconds: int = 30 * 24 * 3600
    mapbox_request_timeout_seconds: float = 5.0

    reverter_window_seconds: int = 120
    optimization_max_solve_seconds: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
