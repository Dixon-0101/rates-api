from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from rates_api.application.current_rates import CurrentRates
from rates_api.application.get_current_rates import GetCurrentRates
from rates_api.domain.conversion import Conversion
from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.exchange_rate import ExchangeRate
from rates_api.domain.invalid_rate import InvalidRate
from rates_api.domain.rate_not_available import RateNotAvailable

MONEY_PLACES = Decimal("0.01")
RATE_PLACES = Decimal("1e-16")
MAX_AMOUNT = Decimal("1e15")


class ConvertAmount:
    """
    Caso de uso: convierte un monto con la tasa vigente. Usa el par directo; si no existe, pasa por una
    moneda intermedia (p. ej. EUR → VES → USD con las dos tasas del BCV).
    """

    def __init__(self, current_rates: GetCurrentRates) -> None:
        self._current_rates = current_rates

    async def run(
        self, amount: Decimal, from_code: CurrencyCode, to_code: CurrencyCode, provider: str, on: date | None = None,
    ) -> Conversion:
        """Convierte con la tasa vigente hoy, o la vigente el día ``on`` (la fecha valor aplica igual)."""
        if not amount.is_finite() or amount <= 0 or amount > MAX_AMOUNT:
            raise InvalidRate("amount must be positive and finite")
        snapshot = await self._current_rates.run(provider, on)
        rate, effective_date, via_base = self._find_rate(snapshot, from_code, to_code)
        converted = (amount * rate).quantize(MONEY_PLACES, rounding=ROUND_HALF_UP)
        return Conversion(amount, from_code, to_code, rate, converted, effective_date, provider, via_base)

    def _find_rate(self, snapshot: CurrentRates, from_code: CurrencyCode, to_code: CurrencyCode):
        if from_code == to_code:
            return Decimal(1), snapshot.today, False
        rates = {rate.pair: rate for rate in snapshot.current}
        direct = rates.get((from_code.value, to_code.value))
        if direct:
            return direct.rate, direct.effective_date, False
        return self._through_intermediate(rates, from_code, to_code)

    @staticmethod
    def _through_intermediate(
        rates: dict[tuple[str, str], ExchangeRate], from_code: CurrencyCode, to_code: CurrencyCode,
    ):
        for (start, middle), first in rates.items():
            second = rates.get((middle, to_code.value))
            if start == from_code.value and second:
                rate = (first.rate * second.rate).quantize(RATE_PLACES)
                return rate, min(first.effective_date, second.effective_date), True
        raise RateNotAvailable(from_code.value, to_code.value)
