# Бриф: 011_4_mcp_ui_integrations

## Общий контекст — владелец router
- Задача: `docs/tasks/011_4_mcp_ui_integrations.md`; change: `mcp-ui-integrations`.
- Область: раздел «Интеграции» во frontend. Backend и mcp-service не меняются. Исполнитель backend с явным write scope на `services/frontend`.
- Исходная база: HEAD f168468, в дереве чужой dirty diff сохраняется.
- Пользователь поручил «планирование и реализацию»; один агент выполняет роли последовательно без субагентов.

## Handoff
- role: backend (scope frontend)
- task: страница «Интеграции» с управлением токеном и инструкциями MCP-клиентов
- change: mcp-ui-integrations; tasks: 1.1–2.2
- profile: QG-FULL
- write_scope: services/frontend/**, .docker-compose/docker-compose.frontend.yml, docs/instructions/{frontend,mcp,smoke}.md, README, docs/CHANGELOG.md, этот brief
- read_scope: openspec/changes/mcp-ui-integrations/{design.md,specs,tasks.md}, frontend skill, features/profile, api/client.ts
- skip: backend, mcp-service
- acceptance: критерии 1–8 из docs/tasks/011_4_mcp_ui_integrations.md
- verify: make format/lint/test, e2e Playwright, make be/fe/mcp, /health, mcp_call.py
- baseline: HEAD f168468

## Router
### Проход 1 — 2026-12-24
- Маршрут: router → planner → backend → quality_gate (самопроверка, независимый gate не изображается).

## Planner
### Проход 1 — 2026-12-24
**Итог**
- Создан change `mcp-ui-integrations` (proposal, design, specs integrations-ui / account-ui / agent-workflow, tasks).
- `openspec validate mcp-ui-integrations --strict` → 0 → valid.
- Решения: маршрут `/integrations` по ссылке из профиля, токен только в useState, адрес из `VITE_MCP_BASE_URL`, диалоги Radix AlertDialog.
- Вопросов к пользователю нет.

## Backend
### Проход 1 — 2026-12-24
**Итог**
- Frontend: `features/integrations` (app, hooks, services, ui), маршрут `/integrations` (lazy), ссылка «Интеграции» в профиле, `config/mcp.ts` (`VITE_MCP_BASE_URL`), `types/api/integrations.ts`, build-arg в Dockerfile.
- Токен только в `useState`, в кэше Query лишь статус. Диалоги Radix AlertDialog, вкладки Radix Tabs.
- Тесты: Vitest 56 passed (новые: IntegrationsPage, mcp config), `account.test.tsx` переведён на RouterProvider из-за Link в профиле. e2e `integrations.spec.ts` и весь набор: 20 passed (desktop, mobile).
- `make lint` → 0, `make test` → 0 (backend 169 passed 99%, mcp 33 passed 99%). `make format` отдельно не запускался, lint включает prettier --check.
- `make be`, `make fe`, `make mcp` → 0, /health 8809, 8810, 8811 → 200.
- Ручная проверка через UI (Playwright) и `mcp_call.py`: ссылка после выпуска вызывает whoami/search_cosmetics, после перевыпуска старая ссылка → exit 1 «Токен интеграции недействителен или был перевыпущен», новая → exit 0, токена в выводе нет.
- Сверка документации: Gemini CLI (`httpUrl`, `headers`) и Claude Code (`--transport http`, `--header`) подтверждены текущими официальными страницами. Для ChatGPT и Claude Desktop (интерфейс коннекторов) и Cursor страницы не удалось разобрать автоматически, шаги составлены по общеизвестному порядку и могут расходиться с интерфейсом.
- Не выполнялось: реальное подключение ChatGPT, Gemini, Claude, Cursor (нет доступа), независимый gate, коммит, архивация, релиз. Покрытие frontend не измерялось (нет @vitest/coverage-v8 в зависимостях).

## Quality_gate
### Проход 1 — не выполнялся

