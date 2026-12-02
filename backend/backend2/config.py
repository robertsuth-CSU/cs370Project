# finds root .env file automatically
# regardless of where you run python

import os
from pathlib import Path

from dotenv import load_dotenv


def load_env() -> None:
    load_dotenv()
    if os.getenv("DATABASE_URL"):
        return
    for parent in Path(__file__).resolve().parents:
        env_file = parent / ".env"
        if env_file.is_file():
            load_dotenv(env_file, override=False)
            if os.getenv("DATABASE_URL"):
                break


def get_database_url(override_url: str | None = None) -> str:
    load_env()
    url = override_url or os.getenv("DATABASE_URL", "")
    if not url:
        raise ValueError("DATABASE_URL is not set in .env.")
    return url