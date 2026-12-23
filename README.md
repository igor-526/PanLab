# PanLab

Каркас backend на FastAPI. Для запуска нужны Make, Docker и Docker Compose
версии 2.24.0 или новее. Из корня проекта выполните

```sh
make be
curl -fsS http://localhost:8809/health
```

Команда собирает образ и ждёт готовности контейнера. Ответ сервиса —
`{"status":"ok"}`. Документация API доступна по адресу
[localhost:8809/docs](http://localhost:8809/docs). На чистой копии
не нужны файлы окружения, база данных или предварительная настройка сети.

Для остановки выполните `make be-stop`. Для локальных проверок установите
[uv](https://docs.astral.sh/uv/) и выполните `make full-check`, затем
`(cd services/backend && uv run basedpyright)`.

## Документация

- [Устройство backend и сидирование](docs/instructions/backend.md)
- [Команды Make](docs/instructions/makefile.md)
- [Контракт health](docs/instructions/api-health.md) и [проверка запущенного сервиса](docs/instructions/smoke.md)
- [Архитектура frontend](docs/instructions/frontend.md)
- [Работа агентов](docs/instructions/agents.md) и [входные инструкции](AGENTS.md)
