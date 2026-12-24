# Команды Make

Запускайте из корня проекта. Для контейнеров нужны Docker и Compose от 2.24.0.

| Команда | Действие |
| --- | --- |
| `make be` | Собрать образ и дождаться готовности backend в фоне |
| `make be-attach` | Собрать и запустить backend с выводом журнала |
| `make be-stop` | Остановить backend с сохранением данных |
| `make build`, `make be-build` | Собрать образ |
| `make build-nc`, `make be-build-nc` | Собрать образ без кэша |
| `make fe` | Собрать и запустить клиент в фоне после `make be`, дождаться готовности |
| `make fe-attach` | Собрать и запустить клиент с выводом журнала |
| `make fe-stop` | Остановить клиент |
| `make fe-build` | Собрать образ клиента |
| `make fe-build-nc` | Собрать образ клиента без кэша |
| `make mcp` | Собрать и запустить MCP-сервис после `make be`, дождаться готовности |
| `make mcp-attach` | Собрать и запустить MCP-сервис с выводом журнала |
| `make mcp-stop` | Остановить MCP-сервис |
| `make mcp-build`, `make mcp-build-nc` | Собрать образ MCP (без кэша) |
| `make infra` | Запустить PostgreSQL для [авторизации и сидирования](backend.md) |
| `make format` | Исправить стиль через Ruff (backend и mcp-service), проверить исключения и применить Prettier к клиенту |
| `make lint` | Запустить mypy, Flake8, проверку типов TypeScript, ESLint и проверку Prettier |
| `make test` | Запустить изолированные тесты pytest (порог 90% src каждого сервиса) и Vitest |
| `make full-check` | Последовательно выполнить format, lint и test |

Для проверок нужны uv и [зависимости клиента](frontend.md#локальная-разработка). Отдельно выполните `(cd services/backend && uv run basedpyright)` и `(cd services/mcp-service && uv run basedpyright)`.
Остановить опциональную БД без удаления тома можно командой
`docker compose -p panlab-backend --env-file .docker-compose/.env -f .docker-compose/docker-compose.infra.yml stop db`.
