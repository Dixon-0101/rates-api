"""Utilidades compartidas por las pruebas."""

from datetime import date, datetime, timezone
from decimal import Decimal

from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.exchange_rate import ExchangeRate
from rates_api.domain.rate_publication import RatePublication

VES = CurrencyCode("VES")


def publication(effective: date, usd: str, eur: str | None = None, source: str = "bcv_web") -> RatePublication:
    rates = {CurrencyCode("USD"): Decimal(usd)}
    if eur:
        rates[CurrencyCode("EUR")] = Decimal(eur)
    return RatePublication("bcv", VES, effective, rates, source)


def rate(rate_id: int, effective: date, fetched_hour: int = 10, value: str = "1") -> ExchangeRate:
    return ExchangeRate(
        id=rate_id, provider="bcv", from_code=CurrencyCode("USD"), to_code=VES, rate=Decimal(value),
        effective_date=effective, source="bcv_web", published_at=None,
        fetched_at=datetime(effective.year, effective.month, effective.day, fetched_hour, tzinfo=timezone.utc),
    )
