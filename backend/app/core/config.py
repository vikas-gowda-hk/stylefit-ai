"""Application settings, loaded from environment variables or a local `.env` file."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEV_JWT_SECRET = "development-only-secret-change-before-deploying"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_ROOT.parent / ".env", BACKEND_ROOT / ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    # Application
    app_name: str = "StyleFit AI"
    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    log_json: bool = False
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173,http://localhost:4173,http://localhost:8080"
    trusted_proxy_hops: int = Field(0, ge=0, le=5)

    # First admin, read only by the seed command
    admin_email: str = ""
    admin_password: SecretStr = SecretStr("")

    # Database
    database_url: str = "postgresql+psycopg://stylefit:stylefit@localhost:5432/stylefit"
    db_pool_size: int = 5

    # Authentication
    jwt_secret: SecretStr = SecretStr(DEV_JWT_SECRET)
    access_token_minutes: int = 15
    refresh_token_days: int = 14
    email_token_hours: int = 24
    password_reset_minutes: int = 30
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    require_email_verification: bool = False

    # Rate limiting: memory:// for one process, redis://host:6379 when running several
    rate_limit_enabled: bool = True
    rate_limit_storage_uri: str = "memory://"

    # Email: `outbox` writes messages to var/outbox for local development
    email_backend: Literal["outbox", "smtp"] = "outbox"
    email_from: str = "StyleFit AI <no-reply@stylefit.local>"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_starttls: bool = False

    # Storage: `local` for development, `s3` for any S3-compatible service
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_path: Path = BACKEND_ROOT / "var" / "storage"
    s3_bucket: str = ""
    s3_region: str = "ap-south-1"
    s3_endpoint_url: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: SecretStr = SecretStr("")

    # Uploads and retention
    max_upload_mb: int = Field(10, ge=1, le=25)
    min_photo_width: int = 384
    min_photo_height: int = 512
    unsaved_tryon_retention_hours: int = Field(24, ge=1)
    saved_tryon_retention_days: int = Field(180, ge=1)

    # Virtual try-on provider: none | fashn | replicate_idm_vton | self_hosted
    tryon_provider: Literal["none", "fashn", "replicate_idm_vton", "self_hosted"] = "none"
    tryon_timeout_seconds: int = Field(180, ge=10, le=900)
    tryon_poll_seconds: float = 2.0
    tryon_daily_limit: int = Field(20, ge=1)
    fashn_api_key: SecretStr = SecretStr("")
    fashn_base_url: str = "https://api.fashn.ai/v1"
    fashn_model_name: str = "tryon-v1.6"
    replicate_api_token: SecretStr = SecretStr("")
    replicate_base_url: str = "https://api.replicate.com/v1"
    replicate_idm_vton_version: str = "0513734a452173b8173e907e3a59d19a36266e55b48528559432bd21c7d7e985"
    accept_noncommercial_license: bool = False
    inference_service_url: str = ""
    inference_service_token: SecretStr = SecretStr("")
    pose_model_path: str = ""

    # Commerce
    shipping_fee: int = 79
    free_shipping_threshold: int = 1499

    @field_validator("database_url")
    @classmethod
    def _use_psycopg3(cls, value: str) -> str:
        """Managed providers hand out postgres:// URLs; SQLAlchemy needs the driver name."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @model_validator(mode="after")
    def _refuse_unsafe_production(self) -> Settings:
        if self.environment != "production":
            return self
        problems = []
        secret = self.jwt_secret.get_secret_value()
        if secret == DEV_JWT_SECRET or len(secret) < 32:
            problems.append("JWT_SECRET must be a random value of at least 32 characters")
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE must be true")
        if self.email_backend == "outbox":
            problems.append("EMAIL_BACKEND must be smtp (the outbox stores reset links on disk)")
        if self.storage_backend == "s3" and not self.s3_bucket:
            problems.append("S3_BUCKET is required when STORAGE_BACKEND=s3")
        if problems:
            raise ValueError("Unsafe production configuration: " + "; ".join(problems))
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
