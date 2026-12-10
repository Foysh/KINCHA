"""Load and validate local/hosted model configuration without exposing secrets."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(ENV_FILE, override=False)

_PLACEHOLDER_KEYS = {
    "your-api-key-here",
    "your_api_key_here",
    "paste-your-api-key-here",
    "вставь-сюда-api-ключ",
    "вставьте-сюда-api-ключ",
}


def get_setting(name: str, *aliases: str, default: str = "") -> str:
    """Read a non-empty value from process env or the project .env file.

    Process values have priority. Empty values and template placeholders are
    ignored, so they cannot mask a valid value from the .env file.
    """
    file_values = dotenv_values(ENV_FILE)
    for key in (name, *aliases):
        for raw_value in (os.getenv(key), file_values.get(key)):
            value = str(raw_value or "").strip().strip('"').strip("'")
            if not value or value.lower() in _PLACEHOLDER_KEYS:
                continue
            return value
    return default


def get_model_settings() -> dict[str, str]:
    return {
        "api_key": get_setting("OPENAI_API_KEY", "CLOUD_RU_API_KEY"),
        "base_url": get_setting(
            "OPENAI_BASE_URL",
            default="https://foundation-models.api.cloud.ru/v1",
        ),
        "model": get_setting(
            "OPENAI_MODEL",
            default="GigaChat/GigaChat-4-708B-A41",
        ),
    }


def get_model_configuration_error() -> str | None:
    """Return a safe, actionable configuration error without exposing credentials."""
    settings = get_model_settings()
    if not settings["api_key"]:
        return (
            "Не найден действующий API-ключ. Открой .env в корневой папке проекта "
            "и замени your-api-key-here на ключ Cloud.ru. Используй "
            "OPENAI_API_KEY=... или CLOUD_RU_API_KEY=...."
        )
    return None
