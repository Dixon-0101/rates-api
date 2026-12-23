import pytest

from rates_api.config.invalid_settings import InvalidSettings
from rates_api.config.settings import Settings

BASE = {"DATABASE_URL": "postgresql://localhost/rates", "API_TOKENS": "client_a:" + "x" * 30}


def test_defaults():
    settings = Settings.from_env(BASE)
    assert settings.bcv_interval_s == 900
    assert settings.timezone.key == "America/Caracas"
    assert settings.api_tokens == {"client_a": "x" * 30}


def test_reads_several_clients():
    settings = Settings.from_env({**BASE, "API_TOKENS": "client_a:aaa, client_b : bbb"})
    assert settings.api_tokens == {"client_a": "aaa", "client_b": "bbb"}


def test_collector_does_not_need_tokens():
    assert Settings.from_env({"DATABASE_URL": "postgresql://x"}, require_tokens=False).api_tokens == {}


@pytest.mark.parametrize("override", [
    {"DATABASE_URL": ""},
    {"API_TOKENS": ""},
    {"API_TOKENS": "sin_dos_puntos"},
    {"BCV_INTERVAL_S": "0"},
    {"TIMEZONE": "Marte/Olympus"},
    {"LOG_LEVEL": "verbose"},
])
def test_rejects_invalid_settings(override):
    with pytest.raises(InvalidSettings):
        Settings.from_env({**BASE, **override})
