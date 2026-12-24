from pathlib import Path

from core.exceptions import ClientError


class FormulaGuide:
    """Руководство по формулам из docs/instructions/formulas.md, скопированного в образ."""

    def __init__(self, path: str) -> None:
        self._path = Path(path)

    def text(self) -> str:
        try:
            return self._path.read_text(encoding="utf-8")
        except OSError:
            raise ClientError("Руководство по формулам недоступно в этой сборке сервиса") from None
