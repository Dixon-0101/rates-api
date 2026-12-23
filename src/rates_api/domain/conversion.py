from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from rates_api.domain.currency_code import CurrencyCode


@dataclass(frozen=True)
class Conversion:
    """Resultado de convertir un monto con la tasa vigente."""

    amount: Decimal
    from_code: CurrencyCode
    to_code: CurrencyCode
    rate: Decimal
    converted: Decimal
    effective_date: date
    provider: str
    # Si se pasó por la moneda base (p. ej. EUR → VES → USD).
    via_base: bool
