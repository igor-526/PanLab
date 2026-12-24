## Why

Третий этап MCP (задача `docs/tasks/011_3_mcp_write_and_formulas.md`): агент должен менять таблицу косметики и создавать колонки с формулами. Чтение таблицы (этап 011_2) уже принято. Обычный чат без скиллов должен понимать, как работать с формулами, из описаний инструментов, ресурса и промптов.

## What Changes

- Backend: маршруты записи под `/api/integrations/cosmetics` (строки, ячейки, колонки, справочники, формулы) с авторизацией по `X-Integration-Token`. Создание строки и колонки возвращает `{uuid}`. Запись идёт под блокировкой пользователя, как в обычных маршрутах.
- mcp-service: инструменты строк, колонок, справочников и формул, ресурс `panlab://formulas/guide` из `docs/instructions/formulas.md` (копируется в образ при сборке), три промпта `fill_table`, `create_formula_column_with_helpers`, `cleanup_columns`. Деструктивные инструменты помечены `destructiveHint=true`.
- Скилл `mcp-smoke`: сценарии записи и формул. Документация `docs/instructions/mcp.md`, `formulas.md` (раздел про MCP), CHANGELOG, unit-тесты backend и mcp-service.
- UI и интеграции в интерфейсе не входят (этап 011_4). Пакетных операций нет.

## Capabilities

### New Capabilities

### Modified Capabilities
- `integration-api`: маршруты записи и валидации формул.
- `mcp-service`: инструменты записи и формул, ресурс руководства, промпты.
- `agent-workflow`: сценарии записи и формул в `mcp-smoke`.

## Impact

- Backend: `api/integrations.py`, `core/services` (два новых сервиса, правки `CosmeticService`, `CosmeticCellService`, `CosmeticColumnService`, `IntegrationTokenService`), `core/schemas/api/integration_write.py`, `depends`, тесты. Миграций нет.
- mcp-service: `api/{rows,columns,formulas,prompts}.py`, сервисы, протоколы, репозитории, схемы, `Dockerfile`, compose (`additional_contexts`), тесты.
- Публичная схема OpenAPI расширяется, поэтому профиль QG-FULL.
