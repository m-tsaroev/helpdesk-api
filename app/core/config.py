import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str
    version: str
    debug: bool


settings = Settings(
    app_name=os.getenv("APP_NAME", "Helpdesk API"),
    version=os.getenv("APP_VERSION", "0.4.0"),
    debug=os.getenv("DEBUG", "false").strip().lower() in {"1", "true", "yes", "on"},
)
