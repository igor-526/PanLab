from core.schemas import BatchBody, BatchResult

from .integration_client import IntegrationClient

ROOT = "/api/integrations/cosmetics/batch"


class BatchRepository(IntegrationClient):
    """Пакеты операций через интеграционное API backend."""

    async def apply(
        self, token: str, operations: list[dict[str, object]], dry_run: bool, destructive: bool
    ) -> BatchResult:
        body = BatchBody(operations=operations, dry_run=dry_run).model_dump_json()
        response = await self._send("POST", f"{ROOT}/destructive" if destructive else ROOT, token, body)
        return self._parse(response, BatchResult)
