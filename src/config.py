from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./sporkreatin.db"

    # Auth / JWT — prod'da jwt_secret mutlaka env'den güçlü bir değerle gelmeli.
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 gün
    cookie_secure: bool = True
    cookie_samesite: str = "lax"

    # QR action token linklerinin tabanı. Prod'da public domain, localde localhost.
    public_base_url: str = "https://tracker.avesitesi.xyz"

    s3_endpoint_url: str = "http://localhost:4566"
    s3_access_key: str = "test"
    s3_secret_key: str = "test"
    s3_region: str = "us-east-1"
    s3_bucket: str = "sporkreatin-backups"

    otel_enabled: bool = False
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "sporkreatin"


settings = Settings()
