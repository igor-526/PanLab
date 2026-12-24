from typing import Protocol

from core.entities import GuideTopic


class GuideProtocol(Protocol):
    def text(self, topic: GuideTopic) -> str: ...
