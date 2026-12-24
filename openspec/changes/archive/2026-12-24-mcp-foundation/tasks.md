## 1. Агентные правила

- [x] 1.1 Создать `agents/mcp.md`, обновить `AGENTS.md`, `project-pipeline`, `docs/instructions/agents.md`, `agents/{router,planner,quality_gate}.md` (чеклист MCP)
- [x] 1.2 Проверить ссылки между документами

## 2. Backend: токен и интеграционное API

- [x] 2.1 Модель, миграция `006_integration_token`, entity, протокол и репозиторий
- [x] 2.2 Кодек токена в `utils` с протоколом в `core/protocols/utils`, DI в `depends/utils.py`
- [x] 2.3 `IntegrationTokenService`, схемы API, фабрика в `depends/services.py`
- [x] 2.4 Эндпоинты `/api/auth/integration-token`, зависимость `integration_user`, `api/integrations.py`, `GET /api/integrations/me`, подключение в `main.py`
- [x] 2.5 Очистка токена в логах и Sentry `before_send`
- [x] 2.6 Unit-тесты: хэширование, выпуск и перевыпуск, отзыв, 401, изоляция пользователей, OpenAPI, Sentry; coverage >=90%

## 3. mcp-service

- [x] 3.1 Каркас (Dockerfile, pyproject, uv.lock, Makefile, .env.example, .python-version, .flake8, scripts/start.sh, settings, main)
- [x] 3.2 Слои: `BackendClientProtocol`, `BackendRepository`, `WhoamiService`, DI, инструмент `whoami`
- [x] 3.3 Маршруты `/health`, `/mcp`, `/t/{token}/mcp`, проброс токена, маскирование пути в логах
- [x] 3.4 Перевод ошибок backend 400/401 в ошибки инструмента
- [x] 3.5 Unit-тесты без сети: клиент backend, ошибки, маскирование, маршруты; coverage >=90%

## 4. Docker, Makefile, smoke-скилл

- [x] 4.1 `docker-compose.mcp.yml`, цели `mcp*`, `format/lint/test` для mcp-service, `full-check` рабочий
- [x] 4.2 Скилл `mcp-smoke`: `SKILL.md`, `mcp.json`, `scripts/mcp_call.py`; раздел «MCP» в `docs/instructions/smoke.md`

## 5. Документация и проверки

- [x] 5.1 `docs/instructions/mcp.md`, README, `docs/CHANGELOG.md` (версия не повышается)
- [x] 5.2 `make format`, `make lint`, `make test`, `uv run basedpyright` для backend и mcp-service
- [x] 5.3 `make be`, `make mcp`, smoke по скиллу и критериям задачи (токен не в БД и логах), `/health` обоих контейнеров, запись в brief

