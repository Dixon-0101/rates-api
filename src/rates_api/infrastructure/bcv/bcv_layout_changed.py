class BcvLayoutChanged(Exception):
    """La página o el .xls del BCV ya no tiene la forma esperada: hay que revisar el lector."""

    def __init__(self, detail: str) -> None:
        super().__init__(f"BCV layout changed: {detail}")
