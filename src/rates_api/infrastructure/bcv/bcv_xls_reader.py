import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import xlrd

from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.rate_publication import RatePublication
from rates_api.infrastructure.bcv.bcv_page_parser import BASE, PAGE_BLOCKS, PROVIDER

SOURCE = "bcv_xls"
CARACAS = ZoneInfo("America/Caracas")
HEADER_ROWS = 8
VALUE_DATE = re.compile(r"Fecha Valor:\s*(\d{2})/(\d{2})/(\d{4})")
PUBLISHED_AT = re.compile(r"(\d{2})/(\d{2})/(\d{4}) (\d{2}):(\d{2}) ([AP]M)")
# Columnas numéricas: M.E./US$ compra, venta · Bs./M.E. compra, VENTA. La tasa oficial es la venta en Bs.
SELL_IN_BOLIVARES = 3
NUMERIC_COLUMNS = 4
HOURS_PER_HALF_DAY = 12


class BcvXlsReader:
    """Lee los .xls históricos del BCV: una hoja por día, con Fecha Valor y la tasa de venta en Bs."""

    def read(self, path: Path) -> list[RatePublication]:
        book = xlrd.open_workbook(str(path))
        sheets = (self.parse_sheet([sheet.row_values(i) for i in range(sheet.nrows)]) for sheet in book.sheets())
        return [publication for publication in sheets if publication is not None]

    def parse_sheet(self, rows: list[list]) -> RatePublication | None:
        """Una hoja (filas como listas de celdas). None si no es una hoja de tasas."""
        header = [str(cell) for row in rows[:HEADER_ROWS] for cell in row]
        value_date = next((m for cell in header if (m := VALUE_DATE.search(cell))), None)
        rates = self._rates(rows)
        if not value_date or CurrencyCode("USD") not in rates:
            return None
        effective = date(int(value_date.group(3)), int(value_date.group(2)), int(value_date.group(1)))
        published = next((m for cell in header if (m := PUBLISHED_AT.search(cell))), None)
        return RatePublication(PROVIDER, BASE, effective, rates, SOURCE, _published_at(published))

    @staticmethod
    def _rates(rows: list[list]) -> dict[CurrencyCode, Decimal]:
        wanted = set(PAGE_BLOCKS.values())
        rates: dict[CurrencyCode, Decimal] = {}
        for row in rows:
            # El .xls real trae columnas vacías adelante.
            cells = [cell for cell in row if str(cell).strip() != ""]
            if not cells or str(cells[0]).strip() not in wanted:
                continue
            numbers = [c for c in cells[1:] if isinstance(c, (int, float)) and not isinstance(c, bool)]
            if len(numbers) >= NUMERIC_COLUMNS:
                rates[CurrencyCode(str(cells[0]).strip())] = Decimal(str(numbers[SELL_IN_BOLIVARES]))
        return rates


def _published_at(match: re.Match | None) -> datetime | None:
    if not match:
        return None
    hour = int(match.group(4)) % HOURS_PER_HALF_DAY + (HOURS_PER_HALF_DAY if match.group(6) == "PM" else 0)
    return datetime(int(match.group(3)), int(match.group(2)), int(match.group(1)), hour, int(match.group(5)),
                    tzinfo=CARACAS)
