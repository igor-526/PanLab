from core.schemas import Whoami

from .integration_client import IntegrationClient


class BackendRepository(IntegrationClient):
    """Профиль владельца токена."""

    async def me(self, token: str) -> Whoami:
        response = await self._send("GET", "/api/integrations/me", token)
        return self._parse(response, Whoami)
