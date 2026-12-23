class InvalidSettings(Exception):
    """Una variable de entorno falta o tiene un valor inválido."""

    def __init__(self, variable: str, reason: str) -> None:
        super().__init__(f"Invalid setting {variable}: {reason}")
