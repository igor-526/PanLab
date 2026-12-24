from typing import Protocol


class FormulaGuideProtocol(Protocol):
    def text(self) -> str: ...
