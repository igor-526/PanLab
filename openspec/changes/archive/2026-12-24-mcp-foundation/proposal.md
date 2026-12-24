## Why

Основное управление PanLab переносится в MCP. Для первого этапа нужны авторизация клиента MCP без cookies, узкое интеграционное API backend и отдельный сервис `mcp-service` с минимальным инструментом `whoami`, на котором строятся следующие этапы (задача `docs/tasks/011_1_mcp_foundation.md`).

## What Changes

- Персональный токен интеграции: у пользователя не более одного, бессрочный, перевыпуск мгновенно отзывает прежний; в БД хранится только SHA-256 хэш. Эндпоинты `GET/POST/DELETE /api/auth/integration-token` под cookie-авторизацией.
- Интеграционное API `/api/integrations` с авторизацией по заголовку `X-Integration-Token` (cookie не принимаются), первый маршрут `GET /api/integrations/me`.
- Новый сервис `services/mcp-service` (Streamable HTTP, stateless, без БД) со структурой слоёв как у backend, маршрутами `/health`, `/mcp` (Bearer) и `/t/{token}/mcp`, инструментом `whoami`.
- Роль агента `mcp`, обновление AGENTS.md, пайплайна, инструкций, router/planner/quality_gate; скилл `mcp-smoke` с консольным клиентом.
- Docker compose `docker-compose.mcp.yml`, цели `mcp*` в корневом Makefile и Makefile сервиса, `format/lint/test` охватывают mcp-service. Правка Makefile разрешена задачей прямо.
- Документация: `docs/instructions/mcp.md`, README, CHANGELOG («Не выпущено», версия не повышается).

## Capabilities

### New Capabilities
- `integration-api`: токен интеграции, его жизненный цикл и интеграционное API backend.
- `mcp-service`: сервис MCP, маршруты, проброс токена, инструмент `whoami`.
- `agent-workflow`: роль `mcp`, правила DAG и скилл `mcp-smoke`.

### Modified Capabilities
- `backend-http`: интеграционный префикс подчиняется тем же кодам и форме ошибок.

## Impact

- Backend: `models`, миграция `006_integration_token`, `core/{entities,protocols/repositories,protocols/utils,schemas/api,services}`, `repositories`, `utils`, `depends`, `api`, тесты.
- Новые каталоги `services/mcp-service`, `.docker-compose/docker-compose.mcp.yml`, `.agents/skills/mcp-smoke`, `agents/mcp.md`.
- Новые зависимости mcp-service: официальный пакет `mcp`, `httpx`; версии актуальные на момент работы. В backend зависимостей нет.
- Вне объёма: деплой, OAuth, аудит, пакетные операции, бизнес-инструменты таблицы, UI токена (этап 011_4).

