from typing import Protocol


class TokenProtocol(Protocol):
    def current(self) -> str: ...
