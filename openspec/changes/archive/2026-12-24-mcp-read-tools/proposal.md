## Why

Второй этап MCP (задача `docs/tasks/011_2_mcp_read_tools.md`): агент должен узнавать структуру таблицы косметики и находить средства с произвольной фильтрацией и сортировкой. Основа этапа 1 (токен, `/api/integrations`, `mcp-service`) уже принята.

## What Changes

- Backend: маршруты чтения `GET /api/integrations/cosmetics/schema`, `POST /api/integrations/cosmetics/query`, `GET /api/integrations/cosmetics/rows/{row}` с авторизацией по `X-Integration-Token`. Проекция для LLM: строка `{uuid, name, cells: {<column_uuid>: value}}`, значения справочника `{uuid, label}`. Фильтрация и сортировка переиспользуют `CosmeticTableService` и `TableQuery`.
- mcp-service: инструменты `get_table_schema`, `list_cosmetics`, `search_cosmetics`, `get_cosmetic` (все `readOnlyHint=true`, описания на английском), ресурс `panlab://schema`, поле `next_offset` в неполных ответах.
- Скилл `mcp-smoke`: сценарии чтения. Документация `docs/instructions/mcp.md`, CHANGELOG, unit-тесты backend и mcp-service.
- Запись, формулы-инструменты и UI не входят (этапы 011_3 и 011_4).

## Capabilities

### New Capabilities

### Modified Capabilities
- `integration-api`: маршруты чтения таблицы косметики.
- `mcp-service`: инструменты чтения и ресурс схемы.
- `agent-workflow`: сценарии чтения в `mcp-smoke`.

## Impact

- Backend: `api/integrations.py`, `core/services`, `core/schemas/api`, `repositories/cosmetic_repository.py` (строка по UUID), `depends`, тесты. Миграций нет.
- mcp-service: `api/tables.py`, `core/services`, `core/protocols/repositories`, `core/schemas/{api,projections}`, `repositories`, `depends`, тесты.
- Публичная схема OpenAPI расширяется, поэтому профиль QG-FULL.

