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
Инструменты таблицы лежат в `api/tables.py`, новый инструмент добавляют в `api/tools.py` или аналогичный модуль, логику выносят в сервис `*_service.py`.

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

Все инструменты помечены `readOnlyHint`, описания на английском. Колонки и строки адресуются только по UUID,
наименование — нулевым UUID `00000000-0000-0000-0000-000000000000`.

| Инструмент | Назначение |
| --- | --- |
| `whoami` | Владелец токена |
| `get_table_schema` | Колонки таблицы: `uuid`, `title`, `type`, `editable`, `pinned`, `multiple`, `options` (`{uuid, label}`), `formula`. Вызывать первым. Ресурс `panlab://schema` отдаёт те же данные |
| `list_cosmetics(limit, offset)` | Страница строк без фильтра, `limit` 1–100 (по умолчанию 50), `offset` ≥ 0 |
| `search_cosmetics(filter, sort, limit, offset)` | Фильтр (до 10 групп, до 20 условий) и сортировка (до 5 правил), структура как у `TableQuery` backend |
| `get_cosmetic(row)` | Одна строка по UUID |

Строка имеет вид `{uuid, name, cells: {<column_uuid>: значение}}`. Значение справочника — `{uuid, label}`,
для множественного выбора список таких объектов, пустые значения `null`. Ответ страницы:
`{total, rows, next_offset}`, `next_offset` не `null`, пока `offset + len(rows) < total`.

Действия фильтра по типам колонок (значения enum backend):

| Тип | Действия | Значение |
| --- | --- | --- |
| text | `equals`, `contains`, `regex` | строка |
| integer, decimal | `equals`, `gt`, `gte`, `lt`, `lte` | число |
| date, time, datetime | `equals`, `gt`, `gte`, `lt`, `lte` | `YYYY-MM-DD`, `HH:MM`, `YYYY-MM-DDTHH:MM:00Z` |
| boolean | `is` | `true` или `false` |
| dictionary | `in`, `not_in` | список UUID вариантов |

Пример `search_cosmetics`: названия со словом «крем» по возрастанию.

```json
{"filter": {"groups": [{"logic": null, "conditions": [
  {"logic": null, "column": "00000000-0000-0000-0000-000000000000", "operator": "contains", "value": "крем"}]}]},
 "sort": [{"column": "00000000-0000-0000-0000-000000000000", "direction": "asc"}]}
```

Границы `limit` и `offset` проверяет backend, ошибка приходит с его текстом. Backend-маршруты —
`GET /api/integrations/cosmetics/schema`, `POST /api/integrations/cosmetics/query`, `GET /api/integrations/cosmetics/rows/{row}`.
Записи пока нет, она появится на следующем этапе.

## Деплой

Деплой не входит в этап. При публикации за reverse-proxy (поддомен `mcp.panlab.devil-on-the-wheel.ru`)
не логируйте путь `/t/*`, иначе токен окажется в журналах прокси. Host и Origin проверяет прокси,
защита MCP от DNS rebinding в сервисе отключена.

## Проверка

Smoke выполняется по скиллу [mcp-smoke](../../.agents/skills/mcp-smoke/SKILL.md), см. [smoke](smoke.md#mcp).

