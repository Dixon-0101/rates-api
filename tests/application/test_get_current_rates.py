from datetime import date
from decimal import Decimal

from rates_api.application.get_current_rates import GetCurrentRates
from rates_api.domain.value_date_rule import ValueDateRule
from tests.fakes.in_memory_rate_repository import InMemoryRateRepository
from tests.support import publication

FRIDAY, MONDAY = date(2026, 11, 20), date(2026, 11, 23)


async def _setup(today: date):
    repository = InMemoryRateRepository()
    await repository.save(publication(FRIDAY, "918.7662", "1009.07172979"))
    await repository.save(publication(MONDAY, "925.10"))
    return GetCurrentRates(repository, ValueDateRule(), lambda: today)


async def test_returns_each_pair_once_with_the_rule_applied():
    snapshot = await (await _setup(date(2026, 11, 22))).run("bcv")       # domingo

    pairs = {(r.from_code.value, r.to_code.value): str(r.rate) for r in snapshot.current}
    assert pairs[("USD", "VES")] == "918.7662"
    assert pairs[("VES", "USD")] == str((Decimal(1) / Decimal("918.7662")).quantize(Decimal("1e-16")))
    assert ("EUR", "VES") in pairs
    assert [(r.from_code.value, str(r.rate)) for r in snapshot.announced if r.to_code.value == "VES"] == [("USD", "925.10")]


async def test_switches_on_the_value_date():
    snapshot = await (await _setup(MONDAY)).run("bcv")
    usd = next(r for r in snapshot.current if r.pair == ("USD", "VES"))
    assert str(usd.rate) == "925.10"
    assert snapshot.announced == []
