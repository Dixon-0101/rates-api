from collections import defaultdict
from collections.abc import Callable
from datetime import date, timedelta

from rates_api.application.current_rates import CurrentRates
from rates_api.application.ports.rate_repository import RateRepository
from rates_api.domain.exchange_rate import ExchangeRate
from rates_api.domain.value_date_rule import ValueDateRule

# Ventana de búsqueda: el BCV publica cada día hábil, así que la vigente siempre está mucho más cerca.
LOOKBACK_DAYS = 31


class GetCurrentRates:
    """Caso de uso: la tasa vigente de cada par de un proveedor, según la regla de la fecha valor."""

    def __init__(self, repository: RateRepository, rule: ValueDateRule, today: Callable[[], date]) -> None:
        self._repository = repository
        self._rule = rule
        self._today = today

    async def run(self, provider: str, on: date | None = None) -> CurrentRates:
        """Tasas vigentes hoy, o el día ``on`` (p. ej. la fecha de un pago)."""
        today = on or self._today()
        rates = await self._repository.rates_since(provider, today - timedelta(days=LOOKBACK_DAYS))
        by_pair = self._group_by_pair(rates)
        current = [rate for rates in by_pair.values() if (rate := self._rule.current(rates, today))]
        announced = [rate for rates in by_pair.values() if (rate := self._rule.announced(rates, today))]
        return CurrentRates(provider, today, sorted(current, key=_pair), sorted(announced, key=_pair))

    @staticmethod
    def _group_by_pair(rates: list[ExchangeRate]) -> dict[tuple[str, str], list[ExchangeRate]]:
        groups: dict[tuple[str, str], list[ExchangeRate]] = defaultdict(list)
        for rate in rates:
            groups[rate.pair].append(rate)
        return groups


def _pair(rate: ExchangeRate) -> tuple[str, str]:
    return rate.pair
