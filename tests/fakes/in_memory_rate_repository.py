from datetime import date, datetime, timezone
from decimal import Decimal

from rates_api.application.ports.rate_repository import RateRepository
from rates_api.domain.exchange_rate import ExchangeRate
from rates_api.domain.rate_publication import RatePublication

INVERSE_PLACES = Decimal("1e-16")


class InMemoryRateRepository(RateRepository):
    """Repositorio en memoria con las mismas reglas que PostgreSQL (ambos sentidos, sin duplicados)."""

    def __init__(self) -> None:
        self.rates: list[ExchangeRate] = []
        self.fetched_at = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)

    async def save(self, publication: RatePublication) -> int:
        new_rows = 0
        for code, rate in publication.rates_to_base.items():
            inverse = (Decimal(1) / rate).quantize(INVERSE_PLACES)
            for from_code, to_code, value in ((code, publication.base, rate), (publication.base, code, inverse)):
                if self._exists(publication, from_code, to_code, value):
                    continue
                self.rates.append(ExchangeRate(
                    id=len(self.rates) + 1, provider=publication.provider, from_code=from_code, to_code=to_code,
                    rate=value, effective_date=publication.effective_date, source=publication.source,
                    published_at=publication.published_at, fetched_at=self.fetched_at,
                ))
                new_rows += 1
        return new_rows

    async def rates_since(self, provider: str, since: date) -> list[ExchangeRate]:
        return [rate for rate in self.rates if rate.provider == provider and rate.effective_date >= since]

    async def history(self, since_id: int, limit: int) -> list[ExchangeRate]:
        return [rate for rate in self.rates if rate.id > since_id][:limit]

    def _exists(self, publication: RatePublication, from_code, to_code, value: Decimal) -> bool:
        return any(
            rate.provider == publication.provider and rate.from_code == from_code and rate.to_code == to_code
            and rate.effective_date == publication.effective_date and rate.rate == value
            for rate in self.rates
        )
