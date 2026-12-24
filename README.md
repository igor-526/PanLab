# PanLab

PanLab — веб-приложение на React и FastAPI с регистрацией по email, персональным рабочим пространством
и авторизацией через HttpOnly cookies. Для запуска нужны Make, Docker и Docker
Compose версии 2.24.0 или новее. Подготовьте [переменные окружения](docs/instructions/backend.md#запуск-авторизации),
включая отдельный секрет JWT и пароль PostgreSQL. Из корня проекта выполните

```sh
make infra
make be
make fe
curl -fsS http://localhost:8809/health
```

Откройте [PanLab](http://localhost:8810). После входа откроется личная таблица
«Косметика». Добавляйте средства и колонки, меняйте значения прямо в ячейках,
настраивайте оформление, порядок и закрепление колонок. Для повторяющихся
характеристик создайте колонку-справочник с выбором одного или нескольких вариантов.
Для вычисления срока годности или удельной цены добавьте колонку с формулой.
Таблица подгружает строки порциями по 50, а кнопки справа от «Добавить колонку» открывают
фильтрацию по группам условий и сортировку. API описан в
[инструкции backend](docs/instructions/backend.md#пагинация-фильтрация-и-сортировка).
Для управления через MCP-клиент (ChatGPT, Gemini и другие) выпустите токен интеграции
(`POST /api/auth/integration-token`) и выполните `make mcp`. Сервис слушает порт 8811, подключение
по `http://localhost:8811/t/<токен>/mcp` или заголовком Bearer на `/mcp`. Сейчас доступны `whoami` и
инструменты чтения таблицы косметики, подробности в [инструкции MCP](docs/instructions/mcp.md).
В разделе «База знаний» можно вести личные статьи в Markdown,
раскладывать их по папкам и редактировать визуально. Чтобы выбрать тему или установить
приложение, откройте профиль по имени в шапке или по значку справа внизу на телефоне. Ответ сервиса проверки состояния —
`{"status":"ok"}`. Документация API доступна по адресу
[localhost:8809/docs](http://localhost:8809/docs).
[Проверка процесса](docs/instructions/api-health.md) доступна и без БД, если
миграции и сидирование не требуют подключения.

После работы всегда пересобирайте backend командой `make be`, выполняйте
[smoke](docs/instructions/smoke.md) на обновлённом контейнере и оставляйте
его запущенным с доступным `/health`. Для локальных проверок установите
[uv](https://docs.astral.sh/uv/) и [зависимости клиента](docs/instructions/frontend.md#локальная-разработка). Выполните `make full-check`, затем
`(cd services/backend && uv run basedpyright)`.

## Документация

- [Устройство backend, авторизация и сидирование](docs/instructions/backend.md)
- [API коллекции косметики](docs/instructions/backend.md#api-косметики)
- [Формулы в «Косметике»](docs/instructions/formulas.md)
- [API базы знаний](docs/instructions/backend.md#api-базы-знаний)
- [Команды Make](docs/instructions/makefile.md)
- [Контракт health](docs/instructions/api-health.md) и [проверка запущенного сервиса](docs/instructions/smoke.md)
- [Запуск и проверка frontend](docs/instructions/frontend.md) и [дизайн-система](docs/branding/design.md)
- [MCP-сервис и токен интеграции](docs/instructions/mcp.md)
- [Работа агентов](docs/instructions/agents.md) и [входные инструкции](AGENTS.md)
