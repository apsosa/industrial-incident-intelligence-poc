"""
app/config.py
Reads Oracle and OpenAI settings from environment variables.
"""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    # Oracle
    oracle_host: str
    oracle_port: int
    oracle_service_name: str
    oracle_user: str
    oracle_password: str
    # OpenAI (Phase 4)
    openai_api_key: str
    openai_model: str


def get_settings() -> Settings:
    return Settings(
        oracle_host=os.environ["ORACLE_HOST"],
        oracle_port=int(os.getenv("ORACLE_PORT", "1521")),
        oracle_service_name=os.environ["ORACLE_SERVICE_NAME"],
        oracle_user=os.environ["ORACLE_USER"],
        oracle_password=os.environ["ORACLE_PASSWORD"],
        openai_api_key=os.environ["OPENAI_API_KEY"],
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    )
