# mcp-service Specification

## Purpose

TBD - created by archiving change mcp-foundation. Update Purpose after archive.

## Requirements

### Requirement: Сервис MCP
Система SHALL содержать `services/mcp-service` без БД и сессий (stateless Streamable HTTP), обращающийся только к `/api/integrations` backend с заголовком `X-Integration-Token`. Структура каталогов `src` MUST повторять имена слоёв backend.

#### Scenario: Проверка состояния
- **WHEN** клиент вызывает `GET /health`
- **THEN** ответ 200 `{"status":"ok"}`

#### Scenario: Два способа авторизации
- **WHEN** клиент подключается к `/t/<token>/mcp` либо к `/mcp` с `Authorization: Bearer <token>`
- **THEN** оба адреса обслуживают один MCP-сервер, токен пробрасывается в backend на каждый запрос

#### Scenario: Инструмент whoami
- **WHEN** клиент вызывает `whoami` с действительным токеном
- **THEN** результат содержит данные пользователя из `GET /api/integrations/me`
- **AND** инструмент помечен `readOnlyHint=true`, описание на английском

#### Scenario: Недействительный токен
- **WHEN** backend отвечает 401, в том числе после перевыпуска токена
- **THEN** инструмент возвращает ошибку «токен недействителен или перевыпущен» без перезапуска сервиса

#### Scenario: Ошибка запроса
- **WHEN** backend отвечает 400 с `detail`
- **THEN** инструмент возвращает ошибку с тем же текстом

### Requirement: Секреты в журналах MCP
Сервис SHALL маскировать путь `/t/{token}/mcp` как `/t/***/mcp` и MUST NOT писать токен в логи и Sentry.

#### Scenario: Журнал доступа
- **WHEN** выполнен запрос по `/t/<token>/mcp`
- **THEN** в логах контейнера нет значения токена

### Requirement: Контейнер MCP
`make mcp` SHALL собирать и запускать контейнер `panlab-mcp:latest` на порту `${MCP_PORT:-8811}` в сети `panlab-backend_default` через `env_file` без секции `environment:`, контейнер MUST быть healthy.

#### Scenario: Запуск
- **WHEN** backend запущен и выполнен `make mcp`
- **THEN** контейнер healthy и `/health` отвечает 200

### Requirement: Инструменты чтения таблицы косметики
Сервис SHALL предоставлять инструменты `get_table_schema`, `list_cosmetics(limit, offset)`, `search_cosmetics(filter, sort, limit, offset)` и `get_cosmetic(row)`, все с `readOnlyHint=true` и описаниями на английском, а также ресурс `panlab://schema` с теми же данными, что `get_table_schema`. Ссылки на колонки и строки MUST быть UUID. Ответы SHALL быть сжатыми, пустые значения — null, не более 100 строк за вызов.

#### Scenario: Схема
- **WHEN** клиент вызывает `get_table_schema`
- **THEN** результат содержит все колонки, включая формульные и справочные, со всеми вариантами и UUID
- **AND** описание сообщает, что вызывать его нужно первым

#### Scenario: Страница
- **WHEN** клиент вызывает `list_cosmetics` без аргументов
- **THEN** результат содержит до 50 строк и `total`, а при `offset + len(rows) < total` поле `next_offset`
- **AND** страницы с разным `offset` не пересекаются

#### Scenario: Границы страницы
- **WHEN** передано `limit=0`, `limit=101` или `offset=-1`
- **THEN** инструмент возвращает ошибку с текстом backend

#### Scenario: Расширенный поиск
- **WHEN** клиент вызывает `search_cosmetics` с группами условий («and»/«or», до 10 групп и 20 условий) и сортировкой до 5 правил
- **THEN** результат совпадает с `POST /api/cosmetics/query` для тех же условий, в том числе по формульным колонкам, регулярным выражениям и справочникам (`in`, `not_in`), пустые значения при сортировке в конце
- **AND** `inputSchema` строится из Pydantic-моделей, а описание содержит таблицу действий по типам колонок с точными значениями backend-enum и два примера

#### Scenario: Ошибки данных
- **WHEN** передан чужой UUID колонки, неверное значение или недопустимое действие
- **THEN** инструмент возвращает ошибку с понятным текстом, данные не меняются

#### Scenario: Одна строка
- **WHEN** клиент вызывает `get_cosmetic` для чужого или неизвестного UUID
- **THEN** инструмент возвращает ошибку

#### Scenario: Авторизация
- **WHEN** токен отсутствует или неверен
- **THEN** все инструменты отказывают, а другой токен видит только данные своего пользователя
