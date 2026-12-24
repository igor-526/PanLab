# MCP-сервис

`services/mcp-service` публикует инструменты PanLab по протоколу MCP (Streamable HTTP, без сессий).
Сервис не имеет БД и не хранит токен, на каждый вызов он передаёт токен в backend и обращается только к
префиксу `/api/integrations`. Cookie-авторизацию этот префикс не принимает.

## Запуск

`make mcp` собирает образ `panlab-mcp:latest` и запускает контейнер на порту `${MCP_PORT:-8811}`.
Нужен запущенный backend (`make be`), потому что контейнер подключается к сети `panlab-backend_default`.
Скопируйте `services/mcp-service/.env.example` в `.env`. Остальные цели — `make mcp-stop`, `mcp-attach`, `mcp-build`,
`mcp-build-nc`. `make format`, `make lint`, `make test` выполняются и для mcp-service,
отдельно `(cd services/mcp-service && uv run basedpyright)`.

## Переменные

| Переменная | Назначение |
| --- | --- |
| `BACKEND_URL` | Адрес backend, в compose `http://backend-service:8000` |
| `ENVIRONMENT`, `DEBUG` | Окружение и режим отладки |
| `SENTRY_*` | Подключение Sentry, как у backend |

## Структура

`src` повторяет слои backend: `api` (инструменты и ASGI-middleware), `core/services`,
`core/protocols/{repositories,utils}`, `core/schemas/{api,projections}`, `depends`, `repositories` (клиент backend), `utils`.
Новый инструмент добавляют в `api/tools.py`, логику выносят в сервис `*_service.py`.

## Авторизация

Пользователь выпускает персональный токен интеграции (`POST /api/auth/integration-token`, формат `pl_...`),
у него максимум один токен, он бессрочный и даёт чтение и запись. Перевыпуск мгновенно отключает прежний, `DELETE` отзывает.
Клиент передаёт токен одним из способов:

- в пути `https://<хост>/t/<токен>/mcp`;
- заголовком `Authorization: Bearer <токен>` на `/mcp`.

Без токена сервис отвечает 401 с `detail`. Недействительный или перевыпущенный токен возвращается ошибкой инструмента
«Токен интеграции недействителен или был перевыпущен», ошибка 400 backend передаётся с тем же текстом.
Путь в журнале доступа маскируется как `/t/***/mcp`, токен не попадает в логи сервиса и Sentry.

## Инструменты

`whoami` (`readOnlyHint`) возвращает владельца токена. Бизнес-инструменты таблицы появятся на следующих этапах.

## Деплой

Деплой не входит в этап. При публикации за reverse-proxy (поддомен `mcp.panlab.devil-on-the-wheel.ru`)
не логируйте путь `/t/*`, иначе токен окажется в журналах прокси. Host и Origin проверяет прокси,
защита MCP от DNS rebinding в сервисе отключена.

## Проверка

Smoke выполняется по скиллу [mcp-smoke](../../.agents/skills/mcp-smoke/SKILL.md), см. [smoke](smoke.md#mcp).

