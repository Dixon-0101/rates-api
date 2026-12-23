from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from rates_api.config.invalid_settings import InvalidSettings

DEFAULTS = {
    "TIMEZONE": "America/Caracas",
    "BCV_INTERVAL_S": "900",
    "BCV_TIMEOUT_S": "30",
    "DATABASE_POOL_SIZE": "4",
    "MIGRATIONS_DIR": "migrations",
    "LOG_LEVEL": "INFO",
    "HOST": "0.0.0.0",
    "PORT": "8000",
}
LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}
CLIENT_SEPARATOR = ","
NAME_SEPARATOR = ":"


@dataclass(frozen=True)
class Settings:
    """Configuración estática, leída del entorno una sola vez al arrancar."""

    database_url: str
    # Cliente → token. Formato: API_TOKENS=client_a:xxxx,client_b:yyyy
    api_tokens: dict[str, str]
    timezone: ZoneInfo
    bcv_interval_s: int
    bcv_timeout_s: int
    database_pool_size: int
    migrations_dir: Path
    log_level: str
    host: str
    port: int

    @classmethod
    def from_env(cls, env: Mapping[str, str], require_tokens: bool = True) -> "Settings":
        read = _Reader(env)
        return cls(
            database_url=read.text("DATABASE_URL"),
            api_tokens=_tokens(read.optional("API_TOKENS"), require_tokens),
            timezone=_timezone(read.text("TIMEZONE")),
            bcv_interval_s=read.positive_int("BCV_INTERVAL_S"),
            bcv_timeout_s=read.positive_int("BCV_TIMEOUT_S"),
            database_pool_size=read.positive_int("DATABASE_POOL_SIZE"),
            migrations_dir=Path(read.text("MIGRATIONS_DIR")),
            log_level=read.one_of("LOG_LEVEL", LOG_LEVELS),
            host=read.text("HOST"),
            port=read.positive_int("PORT"),
        )


class _Reader:
    def __init__(self, env: Mapping[str, str]) -> None:
        self._env = env

    def optional(self, name: str) -> str | None:
        value = (self._env.get(name) or "").strip()
        return value or DEFAULTS.get(name)

    def text(self, name: str) -> str:
        value = self.optional(name)
        if not value:
            raise InvalidSettings(name, "is required")
        return value

    def positive_int(self, name: str) -> int:
        text = self.text(name)
        if not text.isdigit() or int(text) == 0:
            raise InvalidSettings(name, "expected a positive integer")
        return int(text)

    def one_of(self, name: str, allowed: set[str]) -> str:
        value = self.text(name).upper()
        if value not in allowed:
            raise InvalidSettings(name, f"expected one of {', '.join(sorted(allowed))}")
        return value


def _tokens(raw: str | None, required: bool) -> dict[str, str]:
    if not raw:
        if required:
            raise InvalidSettings("API_TOKENS", "is required (client:token, comma separated)")
        return {}
    tokens: dict[str, str] = {}
    for entry in raw.split(CLIENT_SEPARATOR):
        client, separator, token = entry.strip().partition(NAME_SEPARATOR)
        if not separator or not client.strip() or not token.strip():
            raise InvalidSettings("API_TOKENS", "each entry must be client:token")
        tokens[client.strip()] = token.strip()
    return tokens


def _timezone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise InvalidSettings("TIMEZONE", "unknown IANA time zone") from error
