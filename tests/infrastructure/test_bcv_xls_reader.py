"""Hoja .xls del BCV con la estructura REAL (copiada de 2_1_2d26_smc.xls, hoja 19112026)."""

from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from rates_api.domain.currency_code import CurrencyCode
from rates_api.infrastructure.bcv.bcv_xls_reader import BcvXlsReader

ROWS = [
    ["", "BANCO CENTRAL DE VENEZUELA", "", "", "", "", "19/11/2026 04:13 PM"], [],
    ["", "", "", "", "TIPO DE CAMBIO DE REFERENCIA"], [],
    ["", "Fecha Operacion: 19/11/2026", "", "Fecha Valor: 20/11/2026"], [], [],
    ["", "", "", "(a) Cotización M.E./US$", "", "Bs./M.E."],
    ["", "", "Moneda/País", "Compra (BID)", "Venta (ASK)", "Compra (BID)", "Venta (ASK)"], [],
    ["", "EUR", "Zona Euro", 1.09824, 1.09829, 1006.54905047, 1009.07172979],
    ["", "USD", "E.U.A.", 1.0, 1.0, 916.4692845, 918.7662],
    ["", "CAD", "Canada", 1.43213, 1.43217, 639.9344225, 641.53826817],
]


def test_reads_value_date_sell_rate_and_publication_time():
    publication = BcvXlsReader().parse_sheet(ROWS)

    assert publication.effective_date == date(2026, 11, 20)
    assert publication.source == "bcv_xls"
    assert publication.rates_to_base[CurrencyCode("USD")] == Decimal("918.7662")
    assert publication.rates_to_base[CurrencyCode("EUR")] == Decimal("1009.07172979")
    assert CurrencyCode("CAD") not in publication.rates_to_base       # solo las 5 de la portada
    assert publication.published_at == datetime(2026, 11, 19, 16, 13, tzinfo=ZoneInfo("America/Caracas"))


def test_ignores_sheets_without_rates():
    assert BcvXlsReader().parse_sheet([["", "Hoja de notas"]]) is None
