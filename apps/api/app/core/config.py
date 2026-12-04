from functools import lru_cache
from typing import Annotated, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://usk:usk@localhost:5432/usk_academic_writer"

    allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    allowed_email_domains: Annotated[list[str], NoDecode] = []

    session_cookie_name: str = "usk_session"
    csrf_cookie_name: str = "usk_csrf"
    csrf_header_name: str = "X-CSRF-Token"
    cookie_secure: bool = True
    session_ttl_hours: int = 12

    password_min_length: int = 10

    @field_validator("allowed_origins", "allowed_email_domains", mode="before")
    @classmethod
    def _split_csv(cls, v: object) -> object:
        if isinstance(v, str):
            return [x.strip().lower() for x in v.split(",") if x.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
