import re
from dataclasses import dataclass

from rates_api.domain.invalid_currency_code import InvalidCurrencyCode

ISO_CODE = re.compile(r"^[A-Z]{3}$")


@dataclass(frozen=True)
class CurrencyCode:
    """Código ISO 4217 de una moneda ("USD", "VES"). Se normaliza a mayúsculas."""

    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().upper()
        if not ISO_CODE.match(normalized):
            raise InvalidCurrencyCode(self.value)
        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value
