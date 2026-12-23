from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.invalid_rate import InvalidRate


@dataclass(frozen=True)
class RatePublication:
    """
    Lo que publica un proveedor en un momento: cuántas unidades de la moneda base vale 1 unidad de cada
    moneda (p. ej. BCV: 1 USD = 918,7662 VES), y desde cuándo rige (``effective_date``, la «Fecha Valor»).
    """

    provider: str
    base: CurrencyCode
    effective_date: date
    # Moneda → unidades de la base por 1 unidad de esa moneda.
    rates_to_base: dict[CurrencyCode, Decimal]
    source: str
    published_at: datetime | None = field(default=None)

    def __post_init__(self) -> None:
        if not self.rates_to_base:
            raise InvalidRate("a publication needs at least one rate")
        if any(rate <= 0 for rate in self.rates_to_base.values()):
            raise InvalidRate("rates must be positive")
