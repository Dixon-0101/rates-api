"""Convierte tasas y conversiones a JSON. Los números van como texto para no perder precisión."""

from typing import Any

from rates_api.application.current_rates import CurrentRates
from rates_api.domain.conversion import Conversion
from rates_api.domain.exchange_rate import ExchangeRate


def rate_to_json(rate: ExchangeRate) -> dict[str, Any]:
    return {
        "history_id": rate.id,
        "from": rate.from_code.value,
        "to": rate.to_code.value,
        "rate": str(rate.rate),
        "effective_date": rate.effective_date.isoformat(),
        "source": rate.source,
        "published_at": rate.published_at.isoformat() if rate.published_at else None,
        "fetched_at": rate.fetched_at.isoformat() if rate.fetched_at else None,
    }


def current_to_json(snapshot: CurrentRates) -> dict[str, Any]:
    return {
        "today": snapshot.today.isoformat(),
        "current": [rate_to_json(rate) for rate in snapshot.current],
        "announced": [rate_to_json(rate) for rate in snapshot.announced],
    }


def conversion_to_json(conversion: Conversion) -> dict[str, Any]:
    return {
        "amount": str(conversion.amount),
        "from": conversion.from_code.value,
        "to": conversion.to_code.value,
        "rate": str(conversion.rate),
        "converted": str(conversion.converted),
        "effective_date": conversion.effective_date.isoformat(),
        "via_intermediate_currency": conversion.via_base,
        "provider": conversion.provider,
    }
