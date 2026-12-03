"""Load application configuration from environment, AWS Secrets Manager, or local api.json."""

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

DEFAULT_DATABASE_URL = "postgresql+psycopg://routes:routes@db:5432/routes"
LOCAL_CONFIG_PATH = Path(os.getenv("API_CONFIG_FILE", "api.json"))


def _load_local_config() -> dict[str, Any]:
    """Read optional local JSON configuration without requiring a file in production."""
    if not LOCAL_CONFIG_PATH.is_file():
        return {}
    try:
        data = json.loads(LOCAL_CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Could not read local config file: {LOCAL_CONFIG_PATH}") from exc
    if not isinstance(data, dict):
        raise TypeError("api.json must contain a JSON object")
    return data


def _load_aws_secret() -> dict[str, Any]:
    """Fetch JSON configuration when AWS_SECRET_ID is configured."""
    secret_id = os.getenv("AWS_SECRET_ID")
    if not secret_id:
        return {}
    try:
        import boto3  # type: ignore[import-untyped]

        client = boto3.client("secretsmanager", region_name=os.getenv("AWS_REGION"))
        response = client.get_secret_value(SecretId=secret_id)
        secret_text = response.get("SecretString")
        if not secret_text:
            raise RuntimeError("AWS secret must use SecretString containing a JSON object")
        secret_data = json.loads(secret_text)
    except Exception as exc:
        if isinstance(exc, RuntimeError):
            raise
        raise RuntimeError("Could not load application configuration from AWS Secrets Manager") from exc
    if not isinstance(secret_data, dict):
        raise TypeError("AWS secret must contain a JSON object")
    return secret_data


@lru_cache(maxsize=1)
def _settings_values() -> dict[str, Any]:
    """Resolve settings with environment variables taking precedence over secret files."""
    values = {"database_url": DEFAULT_DATABASE_URL}
    values.update(_load_local_config())
    values.update(_load_aws_secret())
    if os.getenv("DATABASE_URL"):
        values["database_url"] = os.environ["DATABASE_URL"]
    return values


class Settings:
    """Expose resolved configuration values used by the application."""

    @property
    def database_url(self) -> str:
        return str(_settings_values().get("database_url", DEFAULT_DATABASE_URL))


settings = Settings()
