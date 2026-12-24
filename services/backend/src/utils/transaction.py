from sqlalchemy.ext.asyncio import AsyncSession

from core.protocols.utils import SavepointProtocol


class Transaction:
    """Точка отката внутри транзакции запроса, нужна пробному запуску пакета."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def savepoint(self) -> SavepointProtocol:
        return await self._session.begin_nested()
