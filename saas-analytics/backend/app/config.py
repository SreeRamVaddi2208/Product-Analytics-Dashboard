from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    dwh_database_url: str
    source_db_url: str = ""
    api_source_url: str = ""
    api_source_key: str = ""
    poll_interval_seconds: int = 10
    csv_watch_dir: str = "/app/data/incoming"
    jwt_secret_key: str = "change-this-to-a-256-bit-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    allowed_origins: str = "http://localhost:3000"

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


settings = Settings()
