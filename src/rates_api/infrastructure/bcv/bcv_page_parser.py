import re
from datetime import date
from decimal import Decimal

from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.rate_publication import RatePublication
from rates_api.infrastructure.bcv.bcv_layout_changed import BcvLayoutChanged
from rates_api.infrastructure.bcv.bcv_numbers import parse_ve_decimal

PROVIDER = "bcv"
BASE = CurrencyCode("VES")
SOURCE = "bcv_web"
VALUE_DATE = re.compile(r'Fecha Valor:\s*<span[^>]*content="(\d{4}-\d{2}-\d{2})T')
# Bloques de la portada → moneda (las 5 que publica el BCV).
PAGE_BLOCKS = {"dolar": "USD", "euro": "EUR", "yuan": "CNY", "lira": "TRY", "rublo": "RUB"}
REQUIRED_CURRENCY = "USD"


class BcvPageParser:
    """Lee la portada de www.bcv.org.ve: la «Fecha Valor» y los Bs por unidad de cada moneda."""

    def parse(self, html: str) -> RatePublication:
        value_date = VALUE_DATE.search(html)
        if not value_date:
            raise BcvLayoutChanged("value date (Fecha Valor) not found")
        rates = self._rates(html)
        if CurrencyCode(REQUIRED_CURRENCY) not in rates:
            raise BcvLayoutChanged("USD rate not found")
        return RatePublication(PROVIDER, BASE, date.fromisoformat(value_date.group(1)), rates, SOURCE)

    @staticmethod
    def _rates(html: str) -> dict[CurrencyCode, Decimal]:
        rates: dict[CurrencyCode, Decimal] = {}
        for block, code in PAGE_BLOCKS.items():
            found = re.search(rf'id="{block}".*?<strong[^>]*>\s*([\d.,]+)\s*</strong>', html, re.S)
            if found:
                rates[CurrencyCode(code)] = parse_ve_decimal(found.group(1))
        return rates
