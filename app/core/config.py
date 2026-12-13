from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./employee_management.db"
    jwt_secret: str = "replace-this-with-a-long-random-secret"
    access_token_expire_minutes: int = 60
    initial_admin_email: str = "admin@example.com"
    initial_admin_password: str = "ChangeMe123!"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
