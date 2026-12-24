from core.entities import GUIDES, GuideTopic
from core.exceptions import ClientError
from core.protocols.utils import GuideProtocol


class GuideService:
    """Оглавление и тексты руководств по темам реестра."""

    def __init__(self, guides: GuideProtocol) -> None:
        self._guides = guides

    def index(self) -> str:
        lines = [f"- {topic.value}: {entry.title}. Open {entry.when}." for topic, entry in GUIDES.items()]
        return "PanLab guides. Call get_guide(topic) to read one.\n" + "\n".join(lines)

    def get(self, topic: str | None) -> str:
        if topic is None:
            return self.index()
        try:
            known = GuideTopic(topic)
        except ValueError:
            allowed = ", ".join(item.value for item in GuideTopic)
            raise ClientError(f"Неизвестная тема руководства {topic}. Доступные темы: {allowed}") from None
        return self._guides.text(known)
