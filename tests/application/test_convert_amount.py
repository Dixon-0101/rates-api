from datetime import date
from decimal import Decimal

import pytest

from rates_api.application.convert_amount import ConvertAmount
from rates_api.application.get_current_rates import GetCurrentRates
from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.invalid_rate import InvalidRate
from rates_api.domain.rate_not_available import RateNotAvailable
from rates_api.domain.value_date_rule import ValueDateRule
from tests.fakes.in_memory_rate_repository import InMemoryRateRepository
from tests.support import publication

FRIDAY = date(2026, 11, 20)
THURSDAY = date(2026, 11, 19)


@pytest.fixture
async def convert() -> ConvertAmount:
    repository = InMemoryRateRepository()
    await repository.save(publication(THURSDAY, "916.00"))
    await repository.save(publication(FRIDAY, "918.7662", "1009.07172979"))
    return ConvertAmount(GetCurrentRates(repository, ValueDateRule(), lambda: FRIDAY))


def _codes(source: str, target: str):
    return CurrencyCode(source), CurrencyCode(target)


async def test_dollars_to_bolivares(convert):
    result = await convert.run(Decimal("8"), *_codes("USD", "VES"), "bcv")
    assert result.converted == Decimal("7350.13")
    assert result.rate == Decimal("918.7662")
    assert result.effective_date == FRIDAY and not result.via_base


async def test_bolivares_to_dollars_rounds_to_cents(convert):
    result = await convert.run(Decimal("1000"), *_codes("VES", "USD"), "bcv")
    assert result.converted == Decimal("1.09")


async def test_euros_to_dollars_through_bolivares(convert):
    result = await convert.run(Decimal("10"), *_codes("EUR", "USD"), "bcv")
    assert result.via_base
    assert result.converted == Decimal("10.98")


async def test_same_currency_is_one_to_one(convert):
    assert (await convert.run(Decimal("5"), *_codes("USD", "USD"), "bcv")).converted == Decimal("5.00")


async def test_unknown_pair_is_not_available(convert):
    with pytest.raises(RateNotAvailable):
        await convert.run(Decimal("5"), *_codes("USD", "GBP"), "bcv")


@pytest.mark.parametrize("amount", ["0", "-1", "NaN", "Infinity", "1e16"])
async def test_rejects_invalid_amounts(convert, amount):
    with pytest.raises(InvalidRate):
        await convert.run(Decimal(amount), *_codes("USD", "VES"), "bcv")


async def test_uses_the_rate_in_force_on_a_given_day(convert):
    thursday = await convert.run(Decimal("1"), *_codes("USD", "VES"), "bcv", on=THURSDAY)
    saturday = await convert.run(Decimal("1"), *_codes("USD", "VES"), "bcv", on=date(2026, 11, 21))
    assert (thursday.rate, thursday.effective_date) == (Decimal("916.00"), THURSDAY)
    assert (saturday.rate, saturday.effective_date) == (Decimal("918.7662"), FRIDAY)
