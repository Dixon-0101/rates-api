from dataclasses import dataclass
from datetime import date

from rates_api.domain.exchange_rate import ExchangeRate


@dataclass(frozen=True)
class CurrentRates:
    """Tasas vigentes hoy por par, y las ya anunciadas que todavía no rigen."""

    provider: str
    today: date
    current: list[ExchangeRate]
    announced: list[ExchangeRate]
