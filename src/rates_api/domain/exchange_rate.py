from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from rates_api.domain.currency_code import CurrencyCode


@dataclass(frozen=True)
class ExchangeRate:
    """
    Una tasa guardada para un par: 1 ``from_code`` = ``rate`` ``to_code``. Se guardan ambos sentidos,
    así convertir es siempre multiplicar.
    """

    id: int
    provider: str
    from_code: CurrencyCode
    to_code: CurrencyCode
    rate: Decimal
    effective_date: date
    source: str
    published_at: datetime | None
    fetched_at: datetime

    @property
    def pair(self) -> tuple[str, str]:
        return (self.from_code.value, self.to_code.value)
