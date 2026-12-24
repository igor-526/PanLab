# Бриф: 011_1_mcp_foundation

## Общий контекст — владелец router
- Задача: `docs/tasks/011_1_mcp_foundation.md`; change: `mcp-foundation`.
- Статус: по запросу «планируем» выполнен только planning. Реализация не начиналась.
- Исходная база: HEAD 7f53f65a82d58038087f37b3d307b5dbc5d6323a; untracked только docs/tasks/011_*, 012.
- Окружение: OpenSpec CLI из /tmp/panlab-openspec/node_modules/.bin/openspec (в PATH не найден).

## Router
### Проход 1 — 2026-12-24
- Маршрут: router → planner. Дальше backend/mcp по отдельной команде пользователя.

## Planner
### Проход 1 — 2026-12-24
- Прочитано: задача 011_1, 011_0, AGENTS, пайплайн, agents/planner, backend `depends/auth.py`, `api/auth.py`, `SessionService`, `Profile`, миграции, main specs backend-http, архивный change filtering-sorting как образец.
- Создан change `mcp-foundation`: proposal, design, tasks, specs `integration-api`, `mcp-service`, `agent-workflow`, delta `backend-http`. Код не менялся.
- Решения: `IntegrationTokenService` (зависимости: репозиторий токенов, `UserRepositoryProtocol`, кодек); `/me` возвращает `Profile` через `ProfileService`; кодек — адаптер в `utils` с протоколом в `core/protocols/utils`; mcp-service переписывает `/t/{token}/mcp` на `/mcp` ASGI-middleware.
- Риск: поддержка Python 3.15.3 пакетом `mcp`; при несовместимости вопрос planner.
- Handoff backend: порядок по tasks.md 1→5, write scope — backend, services/mcp-service, compose, оба Makefile (прямое разрешение задачи), agents, skills, docs. Вопросов к пользователю нет.


## Backend
### Проход 1 — 2026-12-24
- Роль и scope: backend по поручению пользователя «Приступай к реализации»; write scope — backend, services/mcp-service, compose, корневой Makefile (прямое разрешение задачи), agents, skills, docs, чекбоксы tasks.md. Makefile сервисов backend и frontend не менялись; Makefile mcp-service скопирован с backend. Коммитов, архивации, повышения версии нет. Чужой dirty diff (pwa-update-prompt, frontend, docs/instructions/frontend.md, docs/tasks) сохранён.
- Backend: модель и миграция `006_integration_token` (alembic current = head), Entity, протокол и репозиторий, кодек токена (`utils/integration_tokens.py` + протокол в `core/protocols/utils`), `IntegrationTokenService`, схемы, `/api/auth/integration-token` (GET/POST/DELETE), `integration_user`, `api/integrations.py` (`GET /api/integrations/me` возвращает `Profile`), `before_send` Sentry очищает токен и секретные заголовки. Backend не логирует заголовки и тела, дополнительной очистки логов не потребовалось.
- mcp-service: слои как у backend, пакет `mcp` 2.4.1 (Python 3.15.3 совместим, образ собрался), клиент backend на `httpx2` (зависимость самого `mcp`, как `httpx2` в backend), stateless JSON, ASGI-middleware переписывает `/t/{token}/mcp` на `/mcp`, токен в contextvars, access-log отключён у uvicorn и ведётся своим с маской `/t/***/mcp`. Защита от DNS rebinding в SDK выключена (Host/Origin проверяет прокси), зафиксировано в docs/instructions/mcp.md.
- Агентные правила, compose, цели make `mcp*`, скилл `mcp-smoke` (SKILL.md, mcp.json, scripts/mcp_call.py), тонкий адаптер .claude, docs, README, CHANGELOG. tasks.md отмечены полностью.
- Проверки (exit 0): `make format`, `make lint`, `make test` — backend 157 passed, coverage 99.05%; mcp-service 15 passed, coverage 99.60%; frontend vitest 44 passed; basedpyright backend и mcp-service 0 errors; `openspec validate mcp-foundation --strict` — valid.
- Сборка: `make be` 0, затем `make mcp` 0. Контейнеры panlab-backend-backend-service-1 (http://127.0.0.1:8809), panlab-mcp-mcp-service-1 (http://127.0.0.1:8811, порт определён через docker compose port), оба healthy; alembic current 006_integration_token (head).
- Smoke по скиллу (тестовый пользователь mcp-smoke@example.com): /health обоих 200; токен без сессии 401, с сессией 200; GET статуса без значения токена; `/me` cookie без токена 401, токен без cookie 200; `list` показывает whoami readOnly=True; `call whoami` по /t/<token>/mcp и Bearer exit 0; неверный токен exit 1 с сообщением «Токен интеграции недействителен или был перевыпущен»; без Bearer 401; после перевыпуска старая ссылка exit 1 без рестарта mcp-service, новая exit 0; DELETE 204, затем exists=false и 401 на /me; OpenAPI новых операций только 200/204/400/401; в БД token_hash длиной 64 и без префикса pl_; значение токена в логах обоих контейнеров 0 вхождений, замаскированный путь есть. Пароль и токен в brief не записаны.
- Замечания и риски: пакет `mcp` 2.x и его API (`MCPServer`, `read_only_hint`) отличаются от FastMCP 1.x; версия закреплена в uv.lock. `mcp.json` содержит живой локальный токен; после DELETE он недействителен (smoke отозвал токен). Тестовый пользователь остаётся в БД стенда. Первый вариант Bearer-режима клиента содержал ошибку склейки URL, исправлена и перепроверена. Playwright e2e не запускался (не относится к задаче).
- Передача quality_gate через router: независимо проверить контейнеры, чеклист MCP из agents/quality_gate.md, структуру src, логи.

## Quality_gate
### Проход 1 — 2026-12-24
- Независимо проверено, не по отчёту backend. `openspec validate mcp-foundation --strict` exit 0.
- Команды (exit): `make format` 0, `make lint` 0, `make test` 0 (backend 157 passed, coverage 99.05%; frontend 44 passed; mcp-service 15 passed, coverage 99.60%), `basedpyright` backend 0 и mcp-service 0, `git diff --check` 0. `make be` 0, `make mcp` 0 после проверок. Образы и контейнеры healthy (backend ID 206ad3bcd48b…, mcp f55890d3a1fb…). Адреса из `docker compose port`: 8809 и 8811.
- Smoke на этих контейнерах (временный пользователь, токен не записан): /health обоих 200; alembic current 006_integration_token (head); три маршрута токена без сессии 401; POST токен с префиксом pl_, GET без значения токена, exists=true; /me с cookie без токена 401, с токеном без cookie 200; mcp_call.py через /t/<token>/mcp и Bearer: list показывает whoami readOnly=True, call whoami успешен; неверный токен exit 1 «Токен интеграции недействителен или был перевыпущен»; после перевыпуска старый токен даёт 401 на backend и exit 1 в MCP без перезапуска, новый exit 0; DELETE 204, затем exists=false. В БД token_hash длиной 64 hex, колонки и FK ON DELETE CASCADE по схеме. В логах обоих контейнеров значения токенов (4 выпущенных) и шаблон pl_… отсутствуют, путь в логе MCP `/t/***/mcp`. OpenAPI: у четырёх новых операций только коды 200/204, 400, 401. compose MCP без `environment:`.
- Структура `services/mcp-service/src` повторяет слои backend (api, core/{services,protocols/{repositories,utils},schemas/{api,projections},entities}, depends, repositories, utils). Модели с русскими docstring и Field(description). Правила роли отражены в AGENTS.md, pipeline, agents/{mcp,router,planner,quality_gate}.md, docs/instructions/agents.md.
- Наблюдения (не дефекты): в `mcp.json` лежит ранее отозванный токен (smoke backend завершился DELETE), файл не менялся при gate; после моих проверок остались временные пользователи gate*@example.com. HEAD ушёл вперёд (b313274, PWA), diff в рабочем дереве от PWA-правок изменился между моими замерами, не относится к этой задаче. Playwright и коммиты не выполнялись.
- Решение: PASS. Архивация, коммит и релиз не выполнялись.

