from rates_api.domain.domain_error import DomainError


class InvalidCurrencyCode(DomainError):
    """El código de moneda no es de 3 letras (ISO 4217)."""

    def __init__(self, value: str) -> None:
        super().__init__(f"Invalid currency code: {value!r}")
