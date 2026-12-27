---
name: mcp-smoke
description: Smoke MCP-сервиса PanLab на пересобранных make be и make mcp - выпуск токена, вызов инструментов через /t/<token>/mcp и Bearer, перевыпуск, проверка логов. Использовать после изменений mcp-service или /api/integrations.
---

# Smoke MCP

Дополняет [smoke](../smoke/SKILL.md) и [docs/instructions/smoke.md](../../../docs/instructions/smoke.md).
**Исключение из правила «smoke без скриптов»:** вызовы MCP выполняет консольный
клиент [scripts/mcp_call.py](scripts/mcp_call.py) на официальном пакете `mcp`,
потому что протокол MCP нельзя воспроизвести через curl. Остальные шаги —
командами в консоли.

## Подготовка

1. Из корня выполните `make be`, затем `make mcp`. MCP зависит от запущенного backend.
2. Определите адреса динамически, не из старых записей.
   ```sh
   BE=http://127.0.0.1:$(docker compose -p panlab-backend -f .docker-compose/docker-compose.backend.yml port backend-service 8000 | cut -d: -f2)
   MCP=http://127.0.0.1:$(docker compose -p panlab-mcp -f .docker-compose/docker-compose.mcp.yml port mcp-service 8000 | cut -d: -f2)
   curl -s $BE/health; curl -s $MCP/health
   ```
   Оба ответа `{"status":"ok"}`, контейнеры healthy.
3. Миграции: `docker exec panlab-backend-backend-service-1 uv run --no-sync alembic current` показывает текущую ревизию с пометкой `(head)`.

## Токен и mcp.json

1. Зарегистрируйте тестового пользователя и сохраните cookie (как в smoke backend):
   `curl -s -c /tmp/mcp.jar -H 'Content-Type: application/json' -d '{"email":"mcp-smoke@example.com","password":"<пароль>","first_name":"Smoke","last_name":"Mcp","middle_name":null}' $BE/api/auth/register`.
   Если пользователь уже есть, выполните `/api/auth/login`.
2. Выпустите токен и обновите `mcp.json` (токен лежит открыто, файл разрешён к коммиту, токен локальный):
   ```sh
   TOKEN=$(curl -s -b /tmp/mcp.jar -X POST $BE/api/auth/integration-token | python3 -c 'import json,sys;print(json.load(sys.stdin)["token"])')
   printf '{\n  "mcpServers": {\n    "panlab": {\n      "url": "%s/t/%s/mcp"\n    }\n  }\n}\n' "$MCP" "$TOKEN" > .agents/skills/mcp-smoke/mcp.json
   ```

## Проверки

Клиент запускается так: `uv run --project services/mcp-service python .agents/skills/mcp-smoke/scripts/mcp_call.py ...` (далее `CALL`).

1. `CALL list` по адресу из mcp.json выводит `whoami` с `readOnly=True`.
2. `CALL call whoami` возвращает JSON с email тестового пользователя, exit 0.
3. Bearer: `CALL --bearer "$TOKEN" --url $MCP/mcp list` и `call whoami` проходят.
4. Неверный токен: `CALL --url $MCP/t/pl_wrong/mcp call whoami` завершается с кодом 1 и сообщением «Токен интеграции недействителен или был перевыпущен».
5. Перевыпуск: повторный `POST /api/auth/integration-token` даёт новый токен, старая ссылка из mcp.json даёт ошибку без перезапуска mcp-service, после обновления mcp.json вызов проходит.
6. Backend: `GET $BE/api/integrations/me` с cookie без токена — 401, с `X-Integration-Token` без cookie — 200; `GET $BE/api/auth/integration-token` не содержит поля token; `DELETE` — 204, затем `exists=false`.
7. БД и логи: в таблице `integration_tokens` только `token_hash` (64 hex), `docker logs` обоих контейнеров не содержат значения токена (`docker logs <контейнер> 2>&1 | grep -c "$TOKEN"` равно 0), в логе MCP путь виден как `/t/***/mcp`.

## Чтение таблицы косметики

Нужны не менее 60 средств, колонки каждого типа (текст, число, дата, boolean, справочник с несколькими вариантами,
формула) и пустые значения. Создайте данные curl-циклом под cookie, например
`for i in $(seq 1 65); do curl -s -b /tmp/mcp.jar -H 'Content-Type: application/json' -d "{"name":"Крем $i"}" $BE/api/cosmetics/rows; done`,
колонки — через `POST /api/cosmetics/columns`, значения — `POST /api/cosmetics/rows/<row>/cells/<column>`.

1. `CALL call get_table_schema` возвращает те же колонки, что `GET /api/cosmetics` (UUID, порядок, варианты, формулы).
2. `CALL call list_cosmetics` даёт 50 строк, `total` и `next_offset=50`. Страницы с `offset` 0 и 50 не пересекаются.
   `limit` 0, `limit` 101 и `offset` -1 завершаются кодом 1 с текстом backend.
3. `CALL call search_cosmetics '<json>'` сравните с `POST $BE/api/cosmetics/query` (cookie) по `total` и порядку UUID строк.
   Сценарии: по условию на каждый тип колонки, группы «and» и «or», сортировка по двум колонкам с пустыми в конце,
   фильтр и сортировка по формуле, `regex`, справочник `in` и `not_in`.
4. Чужой UUID колонки, неверное значение и недопустимое действие (например `regex` для числа) дают код 1 с понятным текстом.
5. `CALL call get_cosmetic '{"row":"<uuid>"}'` возвращает строку, чужой или неизвестный UUID — код 1.
6. Без токена и с неверным токеном инструменты отказывают, второй пользователь со своим токеном видит только свои данные.
7. Ответьте через `mcp_call.py` на три вопроса: «сколько всего средств» (`total`), «найди средства по двум колонкам с сортировкой»,
   «что в справочнике колонки X» (`options` схемы). Ответы сверьте с данными backend.
8. Возьмите UUID двух дополнительных колонок из `get_table_schema`, как в [примере MCP](../../../docs/instructions/mcp.md#формат-строк-и-запросов-чтения).
   Для `list_cosmetics`, `search_cosmetics`, `get_cosmetic` и `get_cosmetics` сравните запросы без `column_uuids`, с `[]` и с двумя UUID.
   Во всех вариантах сверяйте `uuid`, `name` и порядок строк. `cells` содержит все ключи, ни одного или только два выбранных соответственно.
   Повторный `get_table_schema` возвращает тот же полный каталог.

## Руководства

1. `initialize` возвращает `instructions` с правилом про UUID, `get_table_schema` и `get_guide`, строка есть для каждой темы реестра.
2. `CALL get_guide '{}'` даёт оглавление, `get_guide '{"topic":"formulas"}'` совпадает с `formulas.md`, неизвестная тема — код 1 со списком тем.
3. Описание `get_table_schema` и тексты промптов содержат правило про UUID.

## Запись таблицы и формулы

Новый пользователь и токен (ниже второй пользователь для изоляции). Все вызовы через `CALL`, сверка с `GET $BE/api/cosmetics`.

1. `CALL list`: у `delete_cosmetic` и `delete_column` `destructiveHint=True`, у записывающих `readOnly=False`, у `validate_formula`, `get_formula_guide` и `get_guide` `readOnly=True`.
   `prompts/list` даёт `fill_table`, `create_formula_column_with_helpers`, `cleanup_columns`, `resources/list` — `panlab://schema`, `panlab://guides` и `panlab://formulas/guide`, `resources/templates/list` — `panlab://guides/{topic}`.
2. Создайте колонки восьми типов (text, integer, decimal, boolean, date, time, datetime, справочник с `multiple=true` и с `multiple=false`),
   не менее 10 средств (`create_cosmetic` возвращает `uuid`), заполните ячейки `update_cosmetic_cell`. Данные совпадают с `GET /api/cosmetics`.
3. Ошибки (код 1, данные не меняются): запись в формульную и нередактируемую колонку, неверный тип значения, чужой UUID строки и колонки,
   неверный UUID варианта.
4. `set_dictionary_options` добавляет, переименовывает и удаляет варианты, ячейка с удалённым вариантом очищена.
   `update_column`, `reorder_columns`, `pin_column` сохраняются после повторного `GET /api/cosmetics`.
5. `get_guide("formulas")`, `get_formula_guide` и ресурсы `panlab://guides/formulas`, `panlab://formulas/guide` совпадают с `docs/instructions/formulas.md`.
6. `validate_formula` не меняет таблицу (сравните `GET` до и после), на валидной формуле даёт превью до 5 строк, на неверной (опечатка в функции,
   неизвестная колонка, несовместимые типы, деление на ноль) даёт `valid=false` и русские ошибки.
7. `create_formula_column` с неверной формулой не создаёт колонку. Сложный сценарий: две вспомогательные обычные колонки, итоговая формула,
   значения совпадают с расчётом, после изменения исходной ячейки результат пересчитан. `update_formula` меняет выражение.
8a. Агрегаты. Колонка «Цена» (decimal) со значениями 10, 30, пусто, 60. `validate_formula('sum(col("Цена"))', decimal)` даёт
   `aggregates[0].value=100` без изменения таблицы, `sum(col("Наименование"))` — `valid=false` с «Допустимо». `create_formula_column`
   `col("Цена") / sum(col("Цена"))` даёт 0.1, 0.3, пусто, 0.6. `search_cosmetics` с фильтром «цена ≤ 30» и `totals`
   [sum, count, avg по цене] даёт 40, 2, 20 при `limit=1`, а доли строк равны 0.25 и 0.75. `totals` без фильтра — ошибка.
   Фильтр по колонке с агрегатом — ошибка. После изменения цены итог и доли пересчитаны.
8b. Цепочка формул. Цена и объём (decimal), «За мл» = `col("Цена") / col("Объём")`, «Дороже» = `col("За мл") > avg(col("За мл"))`.
   `validate_formula` возвращает `dependencies` с «За мл» (`formula=true`). Цикл (правка «За мл» на `col("Дороже")`) — ошибка с цепочкой.
   Удаление «Цены» отклонено со списком «За мл», «Дороже». Пакет `apply_batch`: колонка `@vol`, формулы `col_id("@vol") * 2` и
   `col_id("@twice") + col_id("@vol")` создаются одним вызовом, значения сверены с `GET /api/cosmetics`.
8. Оба примера из `formulas.md` (фактический срок годности, цена за единицу объёма) воспроизводятся, включая деление на ноль.
9. `delete_column` для источника формулы отклонён с названием формулы, `delete_cosmetic` и `delete_column` формульной колонки удаляют данные.
10. Без токена 401, неверный токен и токен второго пользователя не меняют данные первого, второй пользователь видит только свои.

После проверки оставьте оба контейнера запущенными и повторно проверьте `/health`.
Токен и пароль не копируйте в brief, в нём фиксируйте только коды и результаты.

## Пакеты

Новый пользователь и токен. Клиент на официальном пакете `mcp` вызывает инструменты как в предыдущих разделах.

1. `list`: `apply_destructive_batch` имеет `destructiveHint=True`, `apply_batch` — `False`, `get_cosmetics` — `readOnly=True`.
2. `apply_batch` с `create_columns` (8 обычных, справочник, формульная) возвращает 10 UUID и варианты справочника.
3. `apply_batch` с `create_rows` на 200 строк × 9 ячеек возвращает 200 UUID. Импорт укладывается в 3 вызова вместе с проверкой `get_cosmetics`.
4. `apply_destructive_batch` с `delete_rows_where` и `dry_run=true` отдаёт `affected` и 5 образцов, без `expected_affected` реальный вызов отклоняется, с верным числом удаляет.
5. Пакет с ошибкой во второй операции возвращает «Операция #1 (...)», первая операция не применяется (`search_cosmetics` показывает прежний `total`).
6. В логах backend и MCP нет значения токена.

## Личные воркспейсы

Используйте новый аккаунт, один токен для всех его вызовов и второй аккаунт для проверки изоляции.
Сохраните UUID основного из `list_workspaces`, у нового аккаунта ровно одна запись с `is_primary=true`.

1. `create_workspace` создаёт дополнительное пустое пространство, `update_workspace` меняет его имя.
   `list_workspaces` показывает оба пространства. `get_guide({"topic":"workspaces"})` совпадает с руководством по воркспейсам.
2. Создайте по строке с разными именами в обоих пространствах. Проверьте чтение и запись без UUID и с явным UUID.
   После вызова с дополнительным UUID чтение без UUID снова обращается к основному. Запрос строки из соседней таблицы отклоняется.
3. Вызовите `set_primary_workspace` для дополнительного пространства. При том же токене вызов без UUID работает
   с новым основным, а вызовы с явным UUID исходного пространства по-прежнему работают с исходной таблицей.
4. Перед удалением выполните чтение схемы и строк с целевым UUID. Удаление основного без преемника отклоняется.
   Вызовите `delete_workspace` с UUID нового основного и `replacement_uuid` исходного. Проверьте целостность
   оставшейся таблицы и общей базы знаний, отказ для удалённой цели и запрет удаления последнего.
5. Проверьте отказ для UUID чужого пространства в инструментах чтения, записи, переименования, назначения основным и удаления.
   Повторно проверьте `/health` обоих контейнеров.

## Пресеты таблицы

1. В `tools/list` проверьте `readOnlyHint` у списка и чтения пресетов, `destructiveHint` у удаления и параметр
   `preset_id` у `search_cosmetics`.
2. В выбранном воркспейсе создайте три строки с одинаковой частью наименования и колонку boolean со значениями
   true, false и null. Через `create_filter_preset` сохраните фильтр по наименованию, сортировку и итоги
   `count_empty` и `count_false` по колонке. Вызовите `list_filter_presets` и `get_filter_preset`.
3. Через `search_cosmetics` запросите две страницы с одним `preset_id`, `limit=1` и конфликтующими прямыми
   настройками. Сверьте обе страницы с веб-запросом `POST /api/cosmetics/query`: состав, порядок, `total`,
   итоги по всей выборке и `next_offset`.
4. Выберите созданный пресет в UI и проверьте восстановление настроек. Создайте пресет в UI и прочитайте его
   через MCP. Переименуйте и удалите пресет через MCP, обновите список в UI. Повторное чтение и выборка по
   удалённому UUID, как и обращение к пресету другого воркспейса, возвращают сообщение backend.
