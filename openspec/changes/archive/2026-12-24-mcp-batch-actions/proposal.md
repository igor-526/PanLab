## Why

Все инструменты записи MCP работают с одной сущностью за вызов, поэтому импорт, очистка, миграция значений и перестройка схемы стоят порядка N·M вызовов. При импорте агент исчерпал лимит вызовов за ход: схема создана, строки не записаны.

## What Changes

- Backend: маршруты `POST /api/integrations/cosmetics/batch` (неразрушающие операции) и `POST /api/integrations/cosmetics/batch/destructive` (удаления), каждый пакет выполняется в одной транзакции и переиспользует сервисы одиночных операций.
- Backend: `POST /api/integrations/cosmetics/rows/get` для чтения нескольких строк по UUID.
- MCP: инструменты `apply_batch`, `apply_destructive_batch`, `get_cosmetics`; одиночные инструменты остаются.
- Ссылки на результаты предыдущих операций через псевдонимы (`as`, `{"ref": "alias"}`), `dry_run`, предпросмотр с числом затрагиваемых строк и обязательным `expected_affected` для удалений строк, отчёт об ошибке с индексом операции.
- Руководство агентам `batch` в `get_guide`, обновление `docs/instructions/mcp.md`, описаний инструментов и CHANGELOG.
- Инвентаризация инструментов и принятое решение — в design.md.

## Capabilities

### New Capabilities
Нет.

### Modified Capabilities
- `integration-api`: пакетные маршруты записи, удаления и чтения строк.
- `mcp-service`: пакетные инструменты, руководство `batch`, аннотации.

## Impact

`services/backend` (api/integrations.py, новый сервис пакетов, схемы, тесты), `services/mcp-service` (api, сервисы, репозитории, тесты), `docs/instructions/mcp.md`, `docs/CHANGELOG.md`. Миграции БД не нужны. Требуются `make be` и `make mcp`.

