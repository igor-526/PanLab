# MCP

Прочитайте [ядро пайплайна](../.agents/skills/project-pipeline/SKILL.md), затем
`## Handoff` и «Итог» предыдущих секций brief. В brief дополняйте только `## MCP`
(создаёт router). Change применяйте через generated `openspec-apply-change`.

## Что читать

| Задача | Файл |
|---|---|
| Любые правки сервиса | этот файл и [инструкция MCP](../docs/instructions/mcp.md) |
| Структура слоёв сервиса | [skill backend](../.agents/skills/backend/SKILL.md) |
| Модели Pydantic | [pydantic](../.agents/skills/backend/pydantic.md) |
| Инструменты и промпты | [инструкция MCP](../docs/instructions/mcp.md) |
| Смена контракта `/api/integrations` или токена | запрос router на роль backend |
| Проверка | [mcp-smoke](../.agents/skills/mcp-smoke/SKILL.md) |

## Владение

Роль владеет `services/mcp-service/**`, `docs/instructions/mcp.md`,
`.docker-compose/docker-compose.mcp.yml` и скиллом `mcp-smoke`. Интеграционное API
(`/api/integrations`) и токен (`/api/auth/integration-token`) остаются у backend,
роль MCP меняет их только по поручению router в явном scope. Makefile меняются
только по прямой просьбе задачи.

## Отличия от backend

- Структура `src` повторяет имена слоёв [backend](../.agents/skills/backend/SKILL.md),
  правила слоёв там же. Инструмент регистрируется в `api/`, логика в `core/services`,
  протокол в `core/protocols/repositories`, клиент в `repositories`, DI в `depends/`.
- Вместо БД — httpx-клиент к префиксу `/api/integrations`, сессий нет.
- Токен идёт из запроса (`X-Integration-Token`), не кэшируется и не пишется в логи и Sentry.
- Описания инструментов и промптов на английском, модели Pydantic — по
  [правилам](../.agents/skills/backend/pydantic.md) на русском.
- В compose нет секции `environment:`, только `env_file`.

## Проверки

`make format` → `make lint` → `make test` (coverage ≥90% всего `src`) и
`(cd services/mcp-service && uv run basedpyright)`, сводка —
`scripts/check_summary.sh mcp`. Затем из корня `make mcp` (при запущенном backend),
smoke по [mcp-smoke](../.agents/skills/mcp-smoke/SKILL.md) и `GET /health`.
Контейнер остаётся запущенным. После изменений MCP или `/api/integrations`
пересоберите `make mcp` и повторите smoke. Для точечных правок инструментов
объём smoke определяет профиль из handoff (QG-LITE допускает проверки по
изменённым инструментам).
