"""Regla de la «Fecha Valor» (portada de las pruebas de legacy API)."""

from datetime import date, datetime, timedelta, timezone

from rates_api.domain.value_date_rule import ValueDateRule
from tests.support import rate

THURSDAY, FRIDAY, MONDAY = date(2026, 11, 19), date(2026, 11, 20), date(2026, 11, 23)
rule = ValueDateRule()


def _published(rate_id: int, effective: date, read_on: date):
    item = rate(rate_id, effective)
    return item.__class__(**{**item.__dict__, "fetched_at": datetime(read_on.year, read_on.month, read_on.day, 16,
                                                                    tzinfo=timezone.utc)})


RATES = [
    _published(1, THURSDAY, THURSDAY - timedelta(days=1)),   # publicada el miércoles 4 PM, rige el jueves
    _published(2, FRIDAY, THURSDAY),                          # publicada el jueves 4 PM, rige el viernes
    _published(3, MONDAY, FRIDAY),                            # publicada el viernes 4 PM, rige el LUNES
]


def test_friday_uses_fridays_rate_even_if_mondays_was_announced():
    assert rule.current(RATES, FRIDAY).id == 2
    assert rule.announced(RATES, FRIDAY).id == 3


def test_weekend_keeps_fridays_rate():
    assert rule.current(RATES, date(2026, 11, 21)).id == 2
    assert rule.current(RATES, date(2026, 11, 22)).id == 2


def test_monday_uses_the_announced_rate():
    assert rule.current(RATES, MONDAY).id == 3
    assert rule.announced(RATES, MONDAY) is None


def test_no_rate_before_the_first_value_date():
    assert rule.current(RATES, date(2026, 11, 18)) is None


def test_same_value_date_latest_read_wins():
    corrected = [rate(10, FRIDAY, fetched_hour=9), rate(11, FRIDAY, fetched_hour=11)]
    assert rule.current(corrected, FRIDAY).id == 11
