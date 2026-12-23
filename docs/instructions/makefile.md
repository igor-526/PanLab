# Команды Make

Запускайте из корня проекта. Для контейнеров нужны Docker и Compose от 2.24.0.

| Команда | Действие |
| --- | --- |
| `make be` | Собрать образ и дождаться готовности backend в фоне |
| `make be-attach` | Собрать и запустить backend с выводом журнала |
| `make be-stop` | Остановить backend с сохранением данных |
| `make build`, `make be-build` | Собрать образ |
| `make build-nc`, `make be-build-nc` | Собрать образ без кэша |
| `make infra` | Запустить отдельный PostgreSQL для [сидирования](backend.md#сидирование) |
| `make format` | Исправить стиль через Ruff и проверить исключения |
| `make lint` | Запустить mypy и Flake8 |
| `make test` | Запустить изолированные тесты с порогом покрытия 90% всего src |
| `make full-check` | Последовательно выполнить format, lint и test |

Для проверок нужен uv. Отдельно выполните `(cd services/backend && uv run basedpyright)`.
Остановить опциональную БД без удаления тома можно командой
`docker compose -p panlab-backend --env-file .docker-compose/.env -f .docker-compose/docker-compose.infra.yml stop db`.
