from typing import Protocol


class SavepointProtocol(Protocol):
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...


class TransactionProtocol(Protocol):
    async def savepoint(self) -> SavepointProtocol: ...
