from typing import Protocol

from pydantic import SecretStr


class PasswordProtocol(Protocol):
    async def hash(self, password: SecretStr) -> SecretStr: ...
    async def verify(self, password: SecretStr, encoded: SecretStr) -> bool: ...
