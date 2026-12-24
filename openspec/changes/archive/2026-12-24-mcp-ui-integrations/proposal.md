## Why

Четвёртый этап MCP (задача `docs/tasks/011_4_mcp_ui_integrations.md`). Backend и mcp-service готовы, но пользователь не может получить токен без API. Нужен раздел «Интеграции» в настройках UI с выпуском токена и инструкциями подключения MCP-клиентов.

## What Changes

- Frontend: страница `/integrations` (модуль `features/integrations`) с управлением токеном (создать, перевыпустить, отозвать) через `GET/POST/DELETE /api/auth/integration-token`, одноразовым показом ссылки и токена, копированием и инструкциями для ChatGPT, Gemini, Claude, Cursor и общего JSON.
- Ссылка из профиля («настройки») на раздел. Новый пункт нижнего меню не добавляется.
- Переменная сборки `VITE_MCP_BASE_URL` (пусто, `auto` или URL) задаёт адрес MCP.
- Тесты Vitest и Playwright, документация, smoke, CHANGELOG.
- Backend и mcp-service не меняются.

## Capabilities

### New Capabilities
- `integrations-ui`: раздел «Интеграции» и управление токеном.

### Modified Capabilities
- `account-ui`: переход из профиля в «Интеграции».
- `agent-workflow`: сценарий smoke раздела интеграций.

## Impact

- `services/frontend` (feature, route, types, config, Dockerfile, compose, e2e), `docs/instructions/{frontend,mcp,smoke}.md`, README, CHANGELOG, `docs/CHANGELOG.md`.
- Профиль gate QG-FULL: пересборка `make be`, `make fe`, `make mcp`, e2e и проверка реальным MCP-клиентом.

