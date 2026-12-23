from rates_api.domain.domain_error import DomainError


class InvalidRate(DomainError):
    """Una tasa o un monto no es positivo."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"Invalid rate: {reason}")
