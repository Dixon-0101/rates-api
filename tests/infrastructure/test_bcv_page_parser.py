"""Portada del BCV guardada (20-nov-2026), la misma con la que se probó legacy API."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from rates_api.domain.currency_code import CurrencyCode
from rates_api.infrastructure.bcv.bcv_layout_changed import BcvLayoutChanged
from rates_api.infrastructure.bcv.bcv_page_parser import BcvPageParser

PAGE = Path(__file__).resolve().parents[1] / "fixtures" / "bcv_page.html"


def test_reads_the_saved_bcv_page():
    publication = BcvPageParser().parse(PAGE.read_text(encoding="utf-8"))

    assert publication.effective_date == date(2026, 11, 20)
    assert publication.base == CurrencyCode("VES")
    assert {code.value: value for code, value in publication.rates_to_base.items()} == {
        "USD": Decimal("918.76620000"), "EUR": Decimal("1009.07172979"), "CNY": Decimal("137.82871287"),
        "TRY": Decimal("18.20662144"), "RUB": Decimal("11.22959549"),
    }


def test_a_changed_page_gives_a_clear_error():
    with pytest.raises(BcvLayoutChanged, match="Fecha Valor"):
        BcvPageParser().parse("<html>sin tasas</html>")
