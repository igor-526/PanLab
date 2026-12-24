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

### Requirement: Инструменты записи таблицы косметики
Сервис SHALL предоставлять инструменты `create_cosmetic`, `rename_cosmetic`, `update_cosmetic_cell`, `delete_cosmetic`, `create_column`, `update_column`, `delete_column`, `reorder_columns`, `pin_column`, `set_dictionary_options` с описаниями на английском. Операции MUST быть одиночными, ссылки — только UUID.

#### Scenario: Заполнение таблицы
- **WHEN** клиент создаёт не менее 10 средств и заполняет ячейки восьми типов
- **THEN** данные совпадают с `GET /api/cosmetics`, создание строки и колонки возвращает `{uuid}`, ответы краткие

#### Scenario: Ошибки
- **WHEN** запись в формульную или нередактируемую колонку, неверный тип, чужой UUID или неверный UUID варианта
- **THEN** инструмент возвращает ошибку с текстом `detail` backend, данные не меняются

#### Scenario: Удаление
- **WHEN** вызывается `delete_cosmetic` или `delete_column`
- **THEN** данные удаляются, а удаление колонки-источника формулы отклоняется с названием зависимой формулы

#### Scenario: Справочник
- **WHEN** вызывается `set_dictionary_options` с вариантами без UUID и существующими по UUID
- **THEN** варианты добавляются, переименовываются и удаляются, результат содержит UUID новых вариантов

### Requirement: Описание деструктивных инструментов и формата ячеек
Описание `update_cosmetic_cell` SHALL содержать таблицу формата значения по типам колонок включая справочник. `delete_cosmetic` и `delete_column` SHALL иметь `destructiveHint=true` и описание, требующее явной просьбы пользователя либо подтверждения в чате.

#### Scenario: Список инструментов
- **WHEN** клиент вызывает `tools/list`
- **THEN** у обоих удаляющих инструментов `destructiveHint=true`, а описание ячейки содержит формат для каждого типа

### Requirement: Инструменты формул, руководство и промпты
Сервис SHALL предоставлять `get_formula_guide`, `validate_formula` (`readOnlyHint=true`), `create_formula_column`, `update_formula`, ресурс `panlab://formulas/guide` и промпты `fill_table`, `create_formula_column_with_helpers`, `cleanup_columns`. Текст руководства MUST читаться из `docs/instructions/formulas.md`, скопированного в образ при сборке.

#### Scenario: Руководство
- **WHEN** клиент вызывает `get_formula_guide` или читает ресурс
- **THEN** ответ совпадает с содержимым `formulas.md`

#### Scenario: Проверка без побочных эффектов
- **WHEN** вызывается `validate_formula`
- **THEN** результат содержит `valid`, ошибки на русском и превью до 5 строк, таблица до и после совпадает

#### Scenario: Создание формульной колонки
- **WHEN** вызывается `create_formula_column` с невалидной формулой
- **THEN** колонка не создаётся, ответ содержит ошибки
- **AND** с валидной формулой возвращается `uuid` и превью

#### Scenario: Сложная логика
- **WHEN** агент создаёт две вспомогательные обычные колонки (формулы не читают другие формулы), заполняет их и создаёт итоговую формульную колонку, затем меняет исходное значение
- **THEN** значения итоговой колонки совпадают с ожидаемыми и пересчитываются

#### Scenario: Списки
- **WHEN** клиент вызывает `prompts/list` и `resources/list`
- **THEN** есть три промпта (каждый ссылается на инструменты по именам), схема и руководство

#### Scenario: Авторизация
- **WHEN** токен отсутствует или неверен
- **THEN** изменения невозможны, а другой пользователь не видит изменений
