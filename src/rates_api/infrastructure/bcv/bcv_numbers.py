"""Números en formato venezolano del BCV."""

from decimal import Decimal


def parse_ve_decimal(text: str) -> Decimal:
    """«1.009,07172979» → Decimal("1009.07172979")."""
    return Decimal(text.strip().replace(".", "").replace(",", "."))
