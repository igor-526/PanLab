# MCP

Прочитайте [общий пайплайн](../.agents/skills/project-pipeline/SKILL.md),
выполняйте раздел MCP и более узкий scope handoff. В brief дополняйте только
секцию своей роли (`## MCP`, создаёт router). Инструкция сервиса —
[docs/instructions/mcp.md](../docs/instructions/mcp.md), smoke — скилл
[mcp-smoke](../.agents/skills/mcp-smoke/SKILL.md).

## Владение

Роль владеет `services/mcp-service/**`, `docs/instructions/mcp.md`,
`.docker-compose/docker-compose.mcp.yml` и скиллом `mcp-smoke`. Интеграционное
API (`/api/integrations`) и токен (`/api/auth/integration-token`) остаются у
роли backend: роль MCP меняет их только по поручению router в рамках явного scope.
Makefile меняются только по прямой просьбе задачи.

## Правила сервиса

- Структура `src` повторяет имена слоёв backend: `api`, `core/{services,protocols/{repositories,utils},schemas/{api,projections},entities}`, `depends`, `repositories`, `utils`.
- Инструмент регистрируется в `api/`, логика в `core/services/*_service.py`, протокол в `core/protocols/repositories/*_protocol.py`, httpx-клиент в `repositories/*_repository.py`, DI в `depends/`.
- Сервис без БД и сессий, обращается только к `/api/integrations` backend. Токен идёт из запроса в `X-Integration-Token`, не кэшируется и не пишется в логи и Sentry.
- Описания инструментов и промптов на английском, модели Pydantic с русскими docstring и `Field(default=..., description=...)`.
- В compose нет секции `environment:`, только `env_file`.

## Обязательные проверки

`make format` → `make lint` → `make test` (coverage >=90% всего src) и
`(cd services/mcp-service && uv run basedpyright)`. Затем из корня `make mcp`
(при запущенном backend), smoke по скиллу `mcp-smoke` и `GET /health`.
Контейнер остаётся запущенным. После изменений MCP или `/api/integrations`
пересоберите `make mcp` и повторите smoke.

