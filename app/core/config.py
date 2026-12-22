import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    app_name: str
    version: str
    debug: bool
    database_url: str | None = field(repr=False)
    secret_key: str | None = field(repr=False)
    log_dir: str


settings = Settings(
    app_name=os.getenv("APP_NAME", "Helpdesk API"),
    version=os.getenv("APP_VERSION", "0.10.0"),
    debug=os.getenv("DEBUG", "false").strip().lower() in {"1", "true", "yes", "on"},
    database_url=os.getenv("DATABASE_URL"),
    secret_key=os.getenv("SECRET_KEY"),
    log_dir=os.getenv("LOG_DIR") or "logs",
)
