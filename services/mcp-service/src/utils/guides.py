from pathlib import Path

from core.entities import GUIDES, GuideTopic
from core.exceptions import ClientError


class GuideFiles:
    """Тексты руководств из каталога docs/instructions, скопированного в образ."""

    def __init__(self, directory: str) -> None:
        self._directory = Path(directory)

    def text(self, topic: GuideTopic) -> str:
        try:
            return (self._directory / GUIDES[topic].file).read_text(encoding="utf-8")
        except OSError:
            raise ClientError(f"Руководство {topic.value} недоступно в этой сборке сервиса") from None
