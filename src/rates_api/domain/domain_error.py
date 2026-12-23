"""Base de los errores del dominio: permite distinguirlos de los errores técnicos."""


class DomainError(Exception):
    """Error de reglas del negocio (datos inválidos, tasa inexistente…)."""
