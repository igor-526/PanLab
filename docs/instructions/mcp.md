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
| `GUIDES_DIR` | Каталог руководств, по умолчанию `/app/docs` (заменил `FORMULAS_GUIDE_PATH`) |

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

В интерфейсе токен выпускают в разделе «Интеграции» (профиль → «Интеграции», `/integrations`). Полная ссылка
показывается один раз, дальше видны дата и маска. Адрес MCP во frontend берётся из `VITE_MCP_BASE_URL`, см.
[frontend](frontend.md#раздел-интеграции).

## Инструменты

Описания на английском. Инструменты чтения помечены `readOnlyHint`, инструменты записи — нет, удаляющие
помечены `destructiveHint`. Колонки и строки адресуются только по UUID,
наименование — нулевым UUID `00000000-0000-0000-0000-000000000000`. Одиночные инструменты остаются для простых случаев, массовые операции выполняют пакеты (раздел «Пакеты»).

| Инструмент | Назначение |
| --- | --- |
| `whoami` | Владелец токена и UUID его основного воркспейса |
| `get_table_schema` | Колонки таблицы: `uuid`, `title`, `type`, `editable`, `pinned`, `multiple`, `options` (`{uuid, label}`), `formula`. Вызывать первым для выбранной таблицы. Ресурс `panlab://schema` читает основной воркспейс |
| `list_cosmetics(limit, offset, column_uuids?)` | Страница строк без фильтра, `limit` 1–100 (по умолчанию 50), `offset` ≥ 0 |
| `search_cosmetics(filter, sort, limit, offset, totals, column_uuids?, preset_id?)` | Выборка по фильтру или по сохранённому пресету, с независимой пагинацией |
| `get_cosmetic(row, column_uuids?)` | Одна строка по UUID |

### Воркспейсы

Один токен работает со всеми воркспейсами владельца. Во всех инструментах таблицы, включая формулы и пакеты,
`workspace_uuid` необязателен. Без него используется текущий основной воркспейс. Явный UUID действует на один
вызов. Чужой или удалённый UUID возвращает ошибку. Для многошаговых операций один раз определите UUID
через `list_workspaces` и передавайте его во всех вызовах. При совпадении имён уточните выбор у пользователя.

| Инструмент | Назначение |
| --- | --- |
| `list_workspaces` | Список `{workspaces: [{uuid, name, is_primary}]}` |
| `create_workspace(name)` | Создать пустое пространство и вернуть его описание |
| `update_workspace(workspace_uuid, name)` | Переименовать пространство и вернуть его описание |
| `set_primary_workspace(workspace_uuid)` | Сделать пространство основным, ответ `{ok: true}` |
| `delete_workspace(workspace_uuid, replacement_uuid?)` | Удалить пространство с данными таблицы, ответ `{ok: true}` |

Последнее пространство удалить нельзя. Перед удалением назовите пространство и затронутые данные. Удаление
заполненной таблицы требует подтверждения после перечисления последствий. Для основного пространства пользователь
выбирает преемника, UUID которого передаётся как `replacement_uuid`. База знаний остаётся общей для аккаунта.
Порядок действий для агента описан в [руководстве по воркспейсам](workspaces.md), доступном через `get_guide("workspaces")`.

Управление доступно под `/api/integrations/workspaces`: `GET` возвращает список, `POST` создаёт пространство,
`POST /{workspace_id}` меняет имя, `POST /{workspace_id}/primary` назначает основное, `DELETE /{workspace_id}`
принимает `replacement_uuid` в query. Инструменты таблицы передают выбранный `workspace_uuid` в query маршрутов косметики.
Вызовы создания и изменения формулы без явной цели сначала определяют основной воркспейс через `/api/integrations/me`.
Это сохраняет одну цель для проверки и записи формулы, если основной воркспейс меняется между запросами.

### Формат строк и запросов чтения

Строка имеет вид `{uuid, name, cells: {<column_uuid>: значение}}`. Значение справочника — `{uuid, label}`,
для множественного выбора список таких объектов, пустые значения `null`. Ответ страницы:
`{total, rows, next_offset}`, `next_offset` не `null`, пока `offset + len(rows) < total`.

`list_cosmetics`, `search_cosmetics`, `get_cosmetic` и `get_cosmetics` принимают необязательный список `column_uuids`.
Без параметра `cells` содержит все дополнительные колонки. Список UUID ограничивает `cells` выбранными колонками,
а `[]` даёт пустой объект `cells`. `uuid` и `name` есть в каждом ответе со строками. Фильтр, сортировка,
формулы и итоги используют полный каталог. Неизвестный UUID и UUID колонки другого воркспейса дают ошибку backend.

Чтобы получить только «Цена» и «Объём», вызовите `get_table_schema` в выбранном воркспейсе и найдите эти названия
в полном каталоге. Подставьте найденные UUID в аргументы `list_cosmetics`. Если передали `workspace_uuid` при чтении
схемы, передайте его и при чтении строк.

```json
{"column_uuids": ["10000000-0000-4000-8000-000000000001", "10000000-0000-4000-8000-000000000002"], "limit": 5}
```

Каждая строка содержит наименование и значения только этих двух колонок, включая `null` для пустых ячеек.
При догрузке передайте тот же список вместе с `offset` из `next_offset`.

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

В прямом запросе `search_cosmetics` можно передать до 10 групп по 20 условий, до 5 правил сортировки и до 10 пар
`{column, function}` в `totals`. Итоги рассчитываются по всей отфильтрованной выборке. Они доступны при активном
фильтре. Функции: `sum`, `avg`, `min`, `max`, `count`, `count_distinct`, `count_empty`, `count_true`, `count_false`.
Последние две считают логические значения, `count_empty` считает незаполненные ячейки.

Границы `limit` и `offset` проверяет backend, ошибка приходит с его текстом. Backend-маршруты —
`GET /api/integrations/cosmetics/schema`, `POST /api/integrations/cosmetics/query`, `GET /api/integrations/cosmetics/rows/{row}`
и `POST /api/integrations/cosmetics/rows/get`. MCP передаёт выбор в JSON для POST и повторяемым параметром
`column_uuids` для GET. Пустой список в GET передаётся как `column_uuids=`.

### Пресеты таблицы

| Инструмент | Назначение |
| --- | --- |
| `list_filter_presets()` | Список `{presets: [{uuid, name}]}` выбранного пространства |
| `get_filter_preset(preset_id)` | Снимок `{uuid, name, filter, sort, column_uuids, totals}` |
| `create_filter_preset(name, filter?, sort?, column_uuids?, totals?)` | Сохранить снимок и вернуть `{uuid}` |
| `rename_filter_preset(preset_id, name)` | Изменить имя и вернуть `{ok: true}` |
| `delete_filter_preset(preset_id)` | Удалить пресет по явной просьбе пользователя и вернуть `{ok: true}` |

Выберите воркспейс и найдите пресет по имени через `list_filter_presets`. Для повторных вызовов используйте один
`workspace_uuid`. Передайте найденный UUID в `preset_id` инструмента `search_cosmetics`. Из аргументов выборки
действуют только `limit` и `offset`. Для следующей страницы передайте тот же `preset_id` и `next_offset` предыдущего ответа.

```json
{"preset_id": "10000000-0000-4000-8000-000000000003", "limit": 5, "offset": 5}
```

Чтобы сохранить новый вид таблицы, передайте условия, сортировки, колонки в порядке отображения и итоги
в `create_filter_preset`. Для сохранения ограничения по наименованию используйте обычное условие с нулевым UUID.
Пресет с пустым или отсутствующим `column_uuids` включает все колонки. Для сохранения только наименования
передайте список из одного нулевого UUID. Имя после обрезки крайних пробелов должно содержать от 1 до 63 символов
и быть уникальным в воркспейсе без учёта регистра. Для изменения настроек прочитайте снимок и сохраните новый пресет.

Маршруты интеграционного API расположены под `/api/integrations/cosmetics/presets`. `GET` и `POST` на этом пути
получают список и создают пресет. `GET`, `POST` и `DELETE` на `/presets/{preset_id}` читают снимок, принимают новое
имя и удаляют запись. Для недоступного пресета инструменты возвращают сообщение backend из ответа 404.

### Запись строк и колонок

| Инструмент | Назначение |
| --- | --- |
| `create_cosmetic(name)` | Создать средство, ответ `{uuid}` |
| `rename_cosmetic(row, name)` | Переименовать |
| `update_cosmetic_cell(row, column, value)` | Записать одну ячейку, `null` очищает. Формат значения по типам — в описании инструмента |
| `delete_cosmetic(row)` | Удалить средство (`destructiveHint`) |
| `create_column(title, type, editable, multiple, options)` | Создать обычную колонку, ответ `{uuid}` |
| `update_column(column, changes)` | Частично изменить `title`, `editable`, `multiple`, `fill`, `hint`. Явный `null` в `fill` снимает заливку |
| `delete_column(column)` | Удалить колонку (`destructiveHint`). Источник формулы отклоняется с названием формулы |
| `reorder_columns(uuids)` | Порядок всех дополнительных колонок без наименования |
| `pin_column(column, pinned)` | Закрепить или открепить |
| `set_dictionary_options(column, options)` | Полный список вариантов: существующие `{uuid, label}`, новые `{label}`. Пропущенные удаляются, их значения в ячейках очищаются. Ответ содержит UUID вариантов |

Значения ячеек по типам: text — строка, integer — целое, decimal — число, boolean — `true`/`false`, date — `YYYY-MM-DD`,
time — `HH:MM`, datetime — `YYYY-MM-DDTHH:MM:00Z` (UTC), dictionary — список UUID вариантов (один элемент при `multiple=false`).
Запись в формульную или нередактируемую колонку, неверный тип, чужой UUID и неизвестный вариант возвращают ошибку с текстом backend, данные не меняются.

**Деструктивные вызовы.** `delete_cosmetic` и `delete_column` безвозвратно удаляют данные. Серверного подтверждения нет.
Описание инструментов требует вызывать их только после явной просьбы пользователя, а при неявной сначала спросить подтверждение в чате.

### Пакеты

| Инструмент | Назначение |
| --- | --- |
| `apply_batch(operations, dry_run)` | Неразрушающие операции: `create_columns` (в том числе формульные), `update_columns`, `pin_columns`, `reorder_columns`, `set_options`, `update_formulas`, `create_rows` со значениями ячеек, `rename_rows`, `set_cells`, `set_cells_where`. `destructiveHint=false` |
| `apply_destructive_batch(operations, dry_run)` | `delete_rows`, `delete_rows_where`, `clear_cells_where`, `delete_columns`. `destructiveHint=true`, только по явной просьбе пользователя |
| `get_cosmetics(rows, column_uuids?)` | До 100 строк по UUID в порядке запроса (`readOnlyHint`) |

Пакет атомарный: одна транзакция под блокировкой пользователя, первая ошибка откатывает всё, текст начинается
с «Операция #N (op)». Лимиты: 50 операций, 250 строк и 3000 ячеек, 50 колонок в операции, 500 вариантов справочника,
30 секунд (`BATCH_TIMEOUT_SECONDS` backend). Колонке или строке задают псевдоним `as` и ссылаются на неё как `@псевдоним`
дальше в пакете, вариант справочника — `@псевдоним.Название`. `dry_run` выполняет и откатывает пакет. Операции по фильтру и все
удаления строк требуют `expected_affected` из предпросмотра. Дедупликации нет. Инструменты не содержат бизнес-логики и передают
операции в backend, который проверяет их теми же сервисами, что одиночные. Руководство агенту — тема `batch`
([batch.md](batch.md)). Импорт 200 строк × 10 колонок укладывается в 3 вызова (схема, строки, проверка).

### Формулы

| Инструмент | Назначение |
| --- | --- |
| `get_formula_guide` | Устаревший алиас `get_guide("formulas")`, ресурс `panlab://formulas/guide` отдаёт тот же текст |
| `validate_formula(expression, type)` | Проверка без изменений (`readOnlyHint`). Ответ `{valid, errors, preview, aggregates, dependencies, warnings}`, превью до 5 строк, `aggregates` — значения агрегатов `sum`, `avg`, `min`, `max`, `count`, `count_distinct`, `count_true`, `join` по всей таблице. `valid=false` при ошибке разбора или типов, а также при ошибке вычисления в строке превью (например деление на ноль) |
| `create_formula_column(title, type, expression)` | Проверяет и создаёт колонку. Ответ `{saved, uuid, errors, warnings, preview, aggregates, dependencies}`, `warnings` дополняют предупреждения о зависимых формулах. При ошибке разбора колонка не создаётся. Ошибки вычисления в отдельных строках не мешают сохранению и приходят в `warnings` |
| `update_formula(column, expression)` | Меняет выражение формульной колонки, ревизию сервис подставляет сам |

Формула читает обычные и формульные колонки своей строки и агрегаты (`sum(col("Цена"))`).
Сложную логику собирайте цепочкой формул (до 8) через `col("Название")`, в `apply_batch` — через `col_id("@псевдоним")`.

### Руководства

Сервер передаёт клиенту в `instructions` короткую основную инструкцию (до 25 строк, английский). В ней правила
(UUID служебные и пользователю не показываются, удаление только по явной просьбе), порядок работы
(`get_table_schema` первым) и список тем руководств с условием открытия. Подробные руководства агент открывает сам:

| Способ | Что отдаёт |
|---|---|
| `get_guide()` | Оглавление: тема и когда её открывать |
| `get_guide(topic)` | Текст руководства, `topic` — enum тем в схеме инструмента |
| `panlab://guides`, `panlab://guides/{topic}` | То же как ресурсы |

Правило про UUID и подсказка про `get_guide()` повторены в описании `get_table_schema` и в промптах, потому что часть
клиентов не передаёт `instructions` модели. Правило остаётся рекомендацией, модель может его нарушить.

Реестр тем лежит в `src/core/entities/guides.py`. **Новая тема**: файл руководства в `docs/instructions/`,
значение `GuideTopic` и запись `GUIDES` (`title`, `when`, `file`). Инструкция, оглавление, enum и ресурсы строятся из реестра,
Dockerfile и compose не меняются. Образ копирует весь `docs/instructions` в каталог `GUIDES_DIR` (по умолчанию `/app/docs`).
Руководство по формулам — `formulas.md`, в код текст не дублируется. Формула читает только обычные колонки,
поэтому для сложной логики создайте вспомогательные обычные колонки, заполните их и сошлитесь на них через `col("Название")`.

### Промпты

`prompts/list` содержит `fill_table(task)`, `create_formula_column_with_helpers(goal)` и `cleanup_columns(focus)`.
Каждый описывает шаги и ссылается на инструменты по именам.

Backend-маршруты записи лежат под `/api/integrations/cosmetics`: `POST|DELETE /rows[/{row}]`, `POST /rows/{row}/cells/{column}`,
`POST /columns`, `POST|DELETE /columns/{column}`, `POST /columns/order`, `POST /columns/{column}/pin`, `POST /columns/{column}/options`,
`POST /columns/formula`, `POST /columns/{column}/formula`, `POST /formulas/validate`. Создание строки и колонки отвечает 200 с `{uuid}`,
остальная запись — 204. Контекст источников и ревизию формулы подставляет backend.

## Деплой

Деплой не входит в этап. При публикации за reverse-proxy (поддомен `mcp.panlab.devil-on-the-wheel.ru`)
не логируйте путь `/t/*`, иначе токен окажется в журналах прокси. Host и Origin проверяет прокси,
защита MCP от DNS rebinding в сервисе отключена.

## Проверка

Smoke выполняется по скиллу [mcp-smoke](../../.agents/skills/mcp-smoke/SKILL.md), см. [smoke](smoke.md#mcp).

