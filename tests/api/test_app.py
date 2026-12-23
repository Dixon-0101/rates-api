"""API: token obligatorio por cliente, parámetros validados, rutas nuevas y compatibles con legacy API."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from rates_api.api.api_deps import ApiDeps
from rates_api.api.api_tokens import ApiTokens
from rates_api.api.app_factory import create_app
from rates_api.application.convert_amount import ConvertAmount
from rates_api.application.get_current_rates import GetCurrentRates
from rates_api.application.get_rate_history import GetRateHistory
from rates_api.domain.value_date_rule import ValueDateRule
from tests.fakes.in_memory_rate_repository import InMemoryRateRepository
from tests.support import publication

BOT_TOKEN = "b" * 40
CLIENT_B_TOKEN = "e" * 40
FRIDAY = date(2026, 11, 20)


@pytest.fixture
async def client() -> TestClient:
    repository = InMemoryRateRepository()
    await repository.save(publication(FRIDAY, "918.7662", "1009.07172979"))
    current = GetCurrentRates(repository, ValueDateRule(), lambda: date(2026, 11, 22))
    deps = ApiDeps(
        tokens=ApiTokens({"client_a": BOT_TOKEN, "client_b": CLIENT_B_TOKEN}),
        current_rates=current, history=GetRateHistory(repository), convert=ConvertAmount(current), provider="bcv",
    )
    return TestClient(create_app(deps))


def _auth(token: str = BOT_TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_requires_a_valid_token_but_health_is_open(client):
    assert client.get("/v1/rates/current").status_code == 401
    assert client.get("/v1/rates/current", headers=_auth("x" * 40)).status_code == 401
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 404


def test_each_client_has_its_own_token(client):
    assert client.get("/v1/rates/current", headers=_auth(BOT_TOKEN)).status_code == 200
    assert client.get("/v1/rates/current", headers=_auth(CLIENT_B_TOKEN)).status_code == 200


def test_current_rates_and_the_legacy_compatible_route_match(client):
    current = client.get("/v1/rates/current", headers=_auth()).json()
    legacy = client.get("/bcv/current", headers=_auth()).json()

    assert current == legacy
    assert current["today"] == "2026-11-22"
    usd = next(row for row in current["current"] if row["from"] == "USD" and row["to"] == "VES")
    assert usd["rate"] == "918.7662" and usd["effective_date"] == "2026-11-20"


def test_history_is_incremental(client):
    body = client.get("/bcv/history?since_id=1&limit=2", headers=_auth()).json()
    assert [row["history_id"] for row in body["rows"]] == [2, 3]
    assert body["has_more"] is True


@pytest.mark.parametrize("query", ["since_id=-1", "limit=0", "limit=999999", "since_id=1;DROP"])
def test_invalid_history_params_are_rejected(client, query):
    assert client.get(f"/v1/rates/history?{query}", headers=_auth()).status_code == 422


def test_converts_with_the_current_rate(client):
    body = client.get("/v1/convert?amount=8&from=USD&to=VES", headers=_auth()).json()
    assert body == {
        "amount": "8", "from": "USD", "to": "VES", "rate": "918.7662", "converted": "7350.13",
        "effective_date": "2026-11-20", "via_intermediate_currency": False, "provider": "bcv",
    }


def test_conversion_accepts_a_decimal_comma(client):
    body = client.get("/v1/convert?amount=8,50&from=usd&to=ves", headers=_auth()).json()
    assert body["converted"] == "7809.51"


@pytest.mark.parametrize("query, status", [
    ("amount=abc&from=USD&to=VES", 422),
    ("amount=-5&from=USD&to=VES", 422),
    ("amount=5&from=US1&to=VES", 422),
    ("amount=5&from=USD&to=GBP", 404),
])
def test_conversion_errors(client, query, status):
    assert client.get(f"/v1/convert?{query}", headers=_auth()).status_code == status


def test_short_tokens_refuse_to_start():
    with pytest.raises(ValueError, match="shorter"):
        ApiTokens({"client_a": "corto"})


def test_converts_with_the_rate_of_a_given_day(client):
    body = client.get("/v1/convert?amount=8&from=USD&to=VES&date=2026-11-21", headers=_auth()).json()
    assert body["effective_date"] == "2026-11-20"
    assert client.get("/v1/convert?amount=8&from=USD&to=VES&date=no-es-fecha", headers=_auth()).status_code == 422
    assert client.get("/v1/convert?amount=8&from=USD&to=VES&date=2026-10-01", headers=_auth()).status_code == 404
