# Чеклист MCP

Читайте при изменениях MCP или `/api/integrations` (QG-FULL по эскалации).

- Структура `services/mcp-service/src` повторяет имена слоёв backend.
- `make mcp` выполнен после финальных правок, контейнер healthy, `GET /health` 200.
- Независимо вызваны инструменты через `scripts/mcp_call.py` по `/t/<token>/mcp` и
  Bearer. Неверный токен даёт ошибку, перевыпуск отключает старую ссылку без перезапуска.
- В БД только хэш токена, значение токена отсутствует в логах backend и mcp-service,
  путь в логе MCP замаскирован. В compose MCP нет секции `environment:`.
- Полный сценарий — [mcp-smoke](../mcp-smoke/SKILL.md).
