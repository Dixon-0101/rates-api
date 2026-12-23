import pytest

from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.invalid_currency_code import InvalidCurrencyCode


def test_normalizes_to_uppercase():
    assert CurrencyCode(" usd ").value == "USD"
    assert CurrencyCode("usd") == CurrencyCode("USD")


@pytest.mark.parametrize("value", ["", "US", "USDT", "U5D", "dólar"])
def test_rejects_non_iso_codes(value):
    with pytest.raises(InvalidCurrencyCode):
        CurrencyCode(value)
