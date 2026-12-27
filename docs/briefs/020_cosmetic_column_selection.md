# Бриф задачи 020. Выбор колонок таблицы «Косметика»

## Общий контекст

- Задача — `docs/tasks/020_cosmetic_column_selection.md`.
- Исходный HEAD — `4bdff4c5d6dd69d0a9115bbc9ca0f007ff853fb1`.
- Исходный статус — два незакоммиченных пути, файл задачи и дерево `tmp/`.
- SHA-256 Makefile — `6817efabf45956cddb5475a1ec662c4ad1cb88d4c1720506b6c0276df5363983`.
- SHA-256 services/backend/Makefile и services/mcp-service/Makefile — `e5ad664251641a5a76d3a1308b875d399d89705e7f67bbd37fa4d8cb67cee594`.
- SHA-256 services/frontend/Makefile — `4b3d9a315075da3058934b50712e1c09089385cb818f2a6ce51bc613745b2990`.
- SHA-256 файла задачи — `3cf9abdf0540ad4f56e2acda40c0900b2466a41982418dadcde2f57ddbda6d90`.

## Handoff

- role — backend с UI, mcp, затем quality_gate.
- task — docs/tasks/020_cosmetic_column_selection.md целиком.
- change — openspec/changes/cosmetic-column-selection, прочитать proposal, design, четыре дельты и tasks для сквозного контракта.
- tasks — backend 1.1–2.4, mcp 3.1–3.3. Каждый отмечает только свои пункты узким patch.
- profile — QG-FULL, меняются OpenAPI и контракт интеграций.
- write_scope — backend владеет services/backend/**, services/frontend/**, README.md, docs/instructions/{backend,frontend,smoke}.md, docs/CHANGELOG.md и Backend brief.
- write_scope — mcp владеет services/mcp-service/**, docs/instructions/mcp.md, .agents/skills/mcp-smoke/** и MCP brief. Gate только Quality_gate brief.
- read_scope — базовый контекст и итоги brief, задача, change, назначенная роль и её skills, файлы своего scope и связанные тесты, Makefile для команд.
- Backend — src/api/{cosmetics,integrations}.py, core/schemas/api, CosmeticTableService и CosmeticIntegrationService, depends. UI — src/features/cosmetics/{app,hooks,services,ui}, e2e.
- MCP — src/api/{tables,batch,guides}.py, связанные схемы, сервисы и HTTP-репозиторий, тесты чтения, интеграционные маршруты и DTO backend.
- Gate — все изменённые пути, их владельцы, профили и чеклисты.
- skip — архив, несвязанные ресурсы, tmp/, содержимое .env. Makefile только чтение.
- acceptance — без column_uuids всё, [] только имя, иначе порядок схемы и имя. POST массив, GET повторяемый параметр, пустой список через column_uuids=.
- Проверить одинаковую ошибку чужого и неизвестного UUID, отсутствие скрытых данных строк, сохранение каталога, расчётов, фильтра, сортировки, итогов и порядка пакета.
- Drawer — отмена, применение с первой страницы, выбор всех, изоляция пространств, возврат, перезагрузка, переименование и удаление.
- MCP — все четыре инструмента, полная схема, пример двух UUID из инструкции.
- verify — backend/checks, frontend и MCP по роли, make be, полный smoke, make mcp, полный mcp-smoke, /health и работающие контейнеры. Общие проверки согласовать последовательно.
- baseline — см. «Общий контекст», сохранить исходные файлы и чужие правки.

## Router

### Итог

- Проход 1, 2026-12-27. Планирование OpenSpec, затем backend с UI и MCP, затем независимый QG-FULL.

### Журнал

- `openspec list --json` → 0 → найден локальный корень /srv/PanLab, активных changes нет.

- `openspec validate cosmetic-column-selection --strict` → 0 → change валиден перед архивированием.
- Дельты добавлены в четыре основных спецификации. `openspec validate --specs` → 0 → 12 спецификаций валидны, три предупреждения о существующих заглушках Purpose. Дополнительный прогон с `--strict` → 1 по тем же предупреждениям.
- Change перенесён в `openspec/changes/archive/2026-12-27-cosmetic-column-selection`. `openspec list --json` → 0 → активных changes нет.
- Запись о выборе колонок остаётся в разделе «Не выпущено».

## Planner

### Итог

- Проход 1, 2026-12-27. Готов cosmetic-column-selection, строгая валидация успешна. Профиль QG-FULL.
- Для GET согласованность клиентов обеспечивает повторяемый параметр с отдельным представлением пустого списка. После удаления исключаем устаревший UUID из выбора.

### Журнал

- `openspec list --json` → 0 → локальный корень /srv/PanLab.
- `openspec new change cosmetic-column-selection` → 0 → создан spec-driven change.
- `openspec validate cosmetic-column-selection --strict` → 0 → change валиден.
- `openspec status --change cosmetic-column-selection` → 0 → готовы 4/4 артефакта.

## Backend

### Итог

- Проход 1, 2026-12-27, QG-FULL. Выполнены пункты 1.1–2.4. Backend применяет выбор к строкам после расчётов, веб-клиент сохраняет выбор в памяти отдельно для каждого воркспейса.
- При выборе всех колонок UI возвращается к запросу без `column_uuids`. При устаревшем выборе UI получает актуальный каталог и исключает удалённые UUID, сохраняя остальные отметки.

### Журнал

- `scripts/check_summary.sh backend` → 0 → формат, линтер, 232 теста, покрытие 99,09%, basedpyright 0 ошибок и 0 предупреждений. Полный вывод в `docs/briefs/logs/check-backend.log`.
- В `services/frontend` команды `make format`, `make lint`, `make test`, `make build` → 0, Vitest 66 тестов. Vite сообщает о двух сборочных чанках больше 500 kB.
- `make be` → 0, backend запущен в 10:29:48 МСК. Контейнер `a5714e0101fe39f16e81392b0d1a2576e0cc392dff72cf9c85a1b182838ba6fb`, образ `sha256:7034433441e6ea7cd235318d6ab21793aecf6b5557921a9db6b48417405b84a0` совпадает с `panlab-backend:latest`. Compose публикует порт 8000 на `http://127.0.0.1:8809`. `uv run --no-sync alembic current` в контейнере → 0, `007_personal_workspaces (head)`.
- `make fe` → 0, frontend запущен в 10:30:37 МСК. Контейнер `d4b1bd613a14b57e35809ed55cae83966e3772238f3a5f24846f5df26dd44c92`, образ `sha256:559485835276c001ca2c9e5d031fda9dd712940a8f9c9f479b26f75621e20389`, адрес `http://127.0.0.1:8810`.
- Контейнерный smoke через curl → OpenAPI 200, поля выбора в четырёх маршрутах, 12 операций базы знаний и 13 косметики, auth settings 200, запросы без сессии 401, неизвестный путь 400. Проверены регистрация и дубликат, профиль и правка, смена пароля, отозванные cookies, обновление сессии, выход и повторный вход. На базе знаний проверены Markdown, метаданные, перенос, отказ цикла, пустого пакета, удаления непустой папки, доступ с другой учётной записи и пакетное удаление.
- На опубликованном backend проверены 200 для полного, пустого и частичного вывода и полный каталог `columns`. Сверены `visible_column_uuids`, ключи `values`, `endpoints`, скрытые `formula_issues`, сохранение расчёта по скрытому источнику, фильтр, сортировка, итоги, страницы 50 + 3 без дублей и ошибки пагинации. Чужой и неизвестный UUID дали одинаковую ошибку 400. Интеграционные POST, повторяемый GET и GET с одним пустым параметром дали 200. Сверены состав `cells` и порядок пакета, смешанный параметр дал 400, чтение без токена 401.
- `pnpm test:e2e --workers=2` после исправления проверки `offset` → 0, 30 прошли, 2 пропущены в проектах с неприменимым типом экрана. Проверены учётная запись, база знаний, косметика, справочники, пагинация, фильтрация и сортировка, формулы и агрегаты, интеграции и блокировка таблицы. Новый сценарий прошёл на desktop и mobile. Сверены offset первой страницы и сетевой состав колонок, независимость и восстановление выбора, переименование, удаление и сброс после перезагрузки.
- Финальная проверка в 10:36 МСК → оба контейнера `true healthy`, backend `GET /health` вернул 200 и `{"status":"ok"}`, frontend `GET /` вернул 200.
- `openspec instructions apply --change cosmetic-column-selection --json` → 0, 11/11. `openspec validate cosmetic-column-selection --strict` и `git diff --check` → 0. SHA-256 четырёх Makefile и исходной постановки сверены с брифом.

## MCP

### Итог

- Проход 1, 2026-12-27. Реализованы `column_uuids` в четырёх инструментах, передача через JSON и query-параметр с сохранением пустого выбора. `get_table_schema` возвращает полный каталог.
- Обновлены описания инструментов, встроенные инструкции, руководство MCP и сценарий проверки выбора колонок.
- Полный smoke прошёл, в том числе пример с UUID колонок «Цена» и «Объём» из схемы через `mcp_call.py`. Задачи 3.1–3.3 выполнены.

### Журнал

- `openspec instructions apply --change cosmetic-column-selection --json` → 0 → получены задачи 3.1–3.3.
- `scripts/check_summary.sh mcp` → 0 → формат, линтер, 80 тестов, покрытие 99,91%, basedpyright без замечаний. Полный вывод в `docs/briefs/logs/check-mcp.log`.
- `make mcp` → 0 → образ пересобран, контейнер healthy. Полный вывод в `docs/briefs/logs/020-mcp-build.log`.
- `uv run --project services/mcp-service python /tmp/panlab-020-mcp-smoke.eUAdrLfN.py` → 0 → авторизация, чтение 65 строк, все четыре инструмента в трёх режимах выбора, полный каталог и пример с двумя UUID, руководства, запись, формулы, пакеты 200 × 9, воркспейсы, маскирование токенов. В первом прогоне исправлены ошибки временного сценария. Результат повторного прогона в `docs/briefs/logs/020-mcp-smoke.log`.
- `GET http://127.0.0.1:8811/health` и `GET http://127.0.0.1:8809/health` → 200 → оба ответа `{"status":"ok"}`, оба контейнера запущены и healthy. Контейнер MCP `017906c45ff8`, образ `sha256:23b3097e830b99d49c83257e48c8c386ba56525663c870f9220bf59858bf7486`.

## Quality_gate

### Итог

- Проход 1, 2026-12-27, **PASS QG-FULL**. Сверены постановка, четыре дельты OpenSpec, фактические изменения и интеграционные контракты. HEAD и контрольные суммы Makefile и постановки совпадают с исходными.
- Независимо пройдены статические проверки backend, frontend и MCP, браузерный прогон и проверки опубликованных API. Замечаний по критериям приёмки нет.

### Журнал

- `openspec validate cosmetic-column-selection --strict`, `git diff --check` → 0 → change валиден, ошибок diff нет.
- `make format && make lint && make test && uv run basedpyright` в backend и MCP → 0 → 232 и 80 тестов, покрытие 99,09% и 99,91%, basedpyright без замечаний.
- `make format && make lint && make test && make build && pnpm test:e2e --workers=2` во frontend → 0 → 66 unit-тестов, 30 браузерных прошли, два пропуска по типу экрана. Сценарий выбора колонок прошёл на компьютере и телефоне. Vite предупредил о размере чанков.
- Прямые запросы к опубликованному backend → успешны → OpenAPI, регистрация, полный и ограниченный каталог выдачи, одинаковый 400 для чужого и неизвестного UUID, три интеграционных входа, порядок `cells` и пакета, пустой и повторяемый GET, 400 для смешанного параметра и 401 без токена. Сценарии учётной записи, базы знаний, формул, фильтра, сортировки и изменения схемы также пройдены браузерным и MCP-прогонами.
- `uv run --project services/mcp-service python /tmp/panlab-020-mcp-smoke.eUAdrLfN.py` → 0 → независимый повторный запуск сценария MCP исполнителя. Проверены токены, Bearer, перевыпуск, отзыв и маскирование, три режима выбора во всех четырёх инструментах, пример «Цена» и «Объём» через CLI, формулы, запись, пакеты и воркспейсы.
- `docker inspect`, `docker image inspect`, сверка SHA-256 исходников в контейнерах → 0 → активные образы совпадают с собранными по отчётам исполнителей. Шесть изменённых файлов backend и десять MCP совпадают с файлами в контейнерах. Backend, frontend и MCP запущены и healthy. Alembic `007_personal_workspaces (head)`, оба `/health` и frontend `/` вернули 200.
