# Бриф: 010_filtering_and_sorting

## Общий контекст — владелец router
- Задача: `docs/tasks/<имя>.md`; change: определяет planner (предложение `filtering-sorting`).
- Область: пагинация limit/offset (1..100, по умолчанию 50; offset >=0, по умолчанию 0) с автодогрузкой в UI; универсальный API фильтрации (группы условий с И/ИЛИ, операции по типам колонок, включая справочники и формулы) и сортировки (прямая/обратная) на отдельных Pydantic-сущностях; UI: 3 кнопки справа от «Добавить колонку», два Drawer. Подробности в задаче.
- Запреты: Makefile не менять; архивация, коммит, релиз, тег запрещены; при изменениях бриф — только свои секции.
- Приёмка: контракт pipeline (make format/lint/test, basedpyright, coverage >=90%, make be, smoke, /health, gate).
- Исходная база: HEAD 662f77191bb268f5c5be4a3384052d08cf75fd4a; untracked: docs/tasks/010, 011_0, 012 (чужие 011_0 и 012 не трогать). sha256 Makefile a0dbc034…bcae, services/backend/Makefile e5ad6642…7cd, services/frontend/Makefile 4b3d9a31…2990.
- Окружение: источник сведений, дата проверки, динамическое обнаружение адресов.
- OpenSpec CLI не в PATH; ранее использовался /tmp/panlab-openspec/node_modules/.bin/openspec. Статус: router → planner. Статус передачи и текущая роль. «Принято gate» не означает «закрыто/выпущено».

## Правила совместного заполнения
- Общий файл совпадает именем с задачей. Router создаёт заголовки до передачи.
- Каждый агент дополняет только свою секцию узким patch, не переписывает файл.
- Общий контекст изменяет только router; другие роли ссылаются на него и
  записывают новые решения у себя. Чужие результаты/статусы не исправляются молча.
- Работа идёт последовательно по DAG; при параллельной независимой работе
  владельцы секций всё равно различны. Конфликты согласует router.
- Каждый проход добавляется с датой и номером, прежние записи сохраняются.
- Отдельно отмечаются сделанное, план, наблюдения, команды и exit code.
  Не писать «тесты пройдены», если они не запускались; не копировать секреты.

## Router
### Проход 1 — 2026-12-24
- Маршрут: router → planner → backend → quality_gate.
- Назначенные области записи и зависимости; проверка readiness.
- Передача/полученные замечания/следующий ответственный.

## Planner
### Проход 1 — 2026-12-24
- Прочитано: AGENTS.md, project-pipeline, задача 010, brief, `api/cosmetics.py`, `CosmeticTableService`, `CosmeticRepository`, сущности и схемы колонок/таблицы, main specs cosmetics и backend-http, структура frontend. Исходно `filterable`/`sortable` в `TableColumn` всегда false, пагинации нет. Код, Makefile и чужие файлы не менялись.
- Решения: change `filtering-sorting`; новая capability `table-query` и изменение `cosmetics`. Универсальные сущности запроса отдельно от ресурса; `GET /api/cosmetics` с limit/offset и `POST /api/cosmetics/query`; владелец операции `CosmeticTableService`; фильтрация и сортировка в сервисе над значениями с формулами; нарушения границ — 400 через `ClientError`. Допущения: «И» приоритетнее «ИЛИ», `contains` без учёта регистра, пустые значения в конце сортировки.
- Артефакты: `openspec/changes/filtering-sorting/{proposal,design,tasks}.md`, `specs/table-query/spec.md`, `specs/cosmetics/spec.md`.
- Проверка: `/tmp/panlab-openspec/node_modules/.bin/openspec validate filtering-sorting --strict` — exit 0 («is valid»).
- Критерии: make format/lint/test, coverage >=90% src, uv run basedpyright, frontend lint/test/build, make be, smoke на обновлённом контейнере, /health, независимый gate. Реальных вопросов к пользователю нет.
- Handoff backend: порядок — сущности и схемы, сервис и репозиторий, маршруты, тесты, затем frontend (`services/frontend` в write scope), документация, сборка и smoke. Чекбоксы tasks отмечает backend по факту.

## Backend
### Проход 1 — 2026-12-24
- Роль и scope: backend с write scope на backend, frontend, e2e, тесты, README, docs/instructions, CHANGELOG, эту секцию и чекбоксы tasks.md. Makefile, чужие docs/tasks/011_0 и 012, openspec (кроме чекбоксов) не менялись. Коммит, архивация и тег не выполнялись. Исходный untracked diff (docs/tasks/010, 011_0, 012, brief, change) сохранён.
- Backend. Новые: `core/entities/table_query.py` (FilterOperator, LogicOperator, SortDirection и единственная таблица OPERATORS_BY_TYPE), `core/schemas/api/table_query.py` (Pagination, FilterCondition, FilterGroup, FilterSpec, SortRule, TableQuery с русскими Field description), `core/services/table_query_service.py` (TableQueryService: проверка логики, колонок, действий, значений, предикат с приоритетом «И», сортировка с пустыми в конце). Изменены: `CosmeticTableService.table(workspace, query)` (владелец операции, зависимости прежние), `TableColumn.operators`, `CosmeticTable.total/limit/offset`, колонки filterable и sortable true, репозиторий и протокол (`all(limit, offset)`, `count`), `api/cosmetics.py` (GET limit/offset, POST /query без ветвлений). Границы limit/offset в GET и в теле дают 400 через общий обработчик валидации. Допущения planner выполнены: «И» приоритетнее «ИЛИ», contains без регистра, equals текста с регистром, пустые в конце, тай-брейк по UUID строки (порядок репозитория по uuid, сортировка устойчивая).
- Решение: TableQueryService — вспомогательный класс сервиса без состояния (статические методы), в DI не добавлялся. Без фильтра и сортировки страница читается SQL LIMIT/OFFSET, иначе строки отбираются в памяти (формулы не хранятся). Миграций нет.
- Frontend: `types/tableQuery.ts`, `lib/tableQuery.ts`, `hooks/useNearEnd.ts`, примитивы `ui/primitives/{Drawer,Select,IconButton}.tsx`, `features/cosmetics/ui/{FilterDrawer,SortDrawer}.tsx`, `useCosmetics` на useInfiniteQuery, страница с тремя кнопками, подсказками и сбросом, схема таблицы с total/limit/offset/operators, `services/cosmetics.ts` (GET или POST /query). Тесты `FilterSort.test.tsx` (кнопки и подсказки, последовательное включение полей, сохранение черновика без запроса, применение с offset=0, сортировка и запрет повтора, автодогрузка 50+50+20 без повторов, сборка запроса) и обновлённые фикстуры. e2e `e2e/filtering.spec.ts`.
- Документация: README, docs/instructions/backend.md (раздел «Пагинация, фильтрация и сортировка»), frontend.md, smoke.md, docs/CHANGELOG.md («Не выпущено»).
- Проверки (из корня /srv/PanLab, exit 0 если не указано иное): `make format` 0; `make lint` 0 (mypy, flake8, tsc, eslint, prettier); `make test` 0 — backend 149 passed, coverage всего src 99.03% (порог 90%), frontend vitest 37 passed (6 файлов); `uv run basedpyright` — 0 errors, 0 warnings; `pnpm build` 0.
- Сборка: `make be` 0, образ panlab-backend:latest sha256:5596664649ab…5606, контейнер f2b13f7d87eb…2510 (panlab-backend-backend-service-1), healthy, адрес http://127.0.0.1:8809 из `docker compose port`. Миграции: alembic current 005_formula (head). Для проверки UI выполнен `make fe` 0, фронтенд отвечает 200 на :8810.
- Smoke на контейнере (curl, временная учётная запись): /health 200 `{"status":"ok"}`; OpenAPI 28 путей, у /api/cosmetics/query коды 200, 400, 401; без сессии GET и POST /query 401; 60 средств + колонка integer: GET без параметров 50 строк, total 60, limit 50, offset 0, у колонок filterable true и operators; offset=50 даёт 10 строк; limit=0, limit=101, offset=-1 дают 400 `{"detail":"…"}`; POST /query regex «1$» + desc по наименованию, limit 3 — «Средство 51, 41, 31», total 6; чужой UUID колонки 400; регулярное выражение «(» 400. Финально: контейнер true healthy, GET /health 200.
- Не выполнено: Playwright `filtering.spec.ts` не запускался успешно, chromium не стартует на хосте (нет libnspr4.so, нужен `playwright install --with-deps` с правами root). Сценарий e2e написан, но не подтверждён, ручной проверки UI в браузере не было. Это риск для gate.
- Риски: вычисление фильтра и сортировки в памяти пропорционально размеру таблицы пользователя; регулярные выражения ограничены 256 символами без таймаута; на смену фильтра UI показывает прежние строки до ответа (keepPreviousData). Чекбоксы tasks.md отмечены, кроме e2e-части 3.5 (написан, не запущен) — см. tasks.md.
- Handoff quality_gate: проверить diff в scope, OpenAPI и ответы на том же контейнере, покрытие, Field description новых моделей, импорты слоёв, и по возможности запустить e2e (нужны системные библиотеки chromium).

## Quality_gate
### Проход 1 — 2026-12-24
- Независимо проверено, не по отчёту backend. HEAD 662f771…, sha256 трёх Makefile совпадают с брифом, `git diff --check` чист, docs/tasks/011_0 и 012 не тронуты, коммит, архивация и тег не выполнялись.
- Команды (exit): `openspec validate filtering-sorting --strict` 0; `make format` 0, diff после него неизменён; `make lint` 0; `make test` 0 (backend 149 passed, coverage 99.03% при пороге 90%, vitest 37 passed); `uv run basedpyright` 0 errors; `pnpm build` 0.
- Код: маршруты тонкие (Depends и вызов `CosmeticTableService.table`), PUT/PATCH нет, модульных алиасов Annotated нет, сервисы не импортируют repositories, в `depends` ничего не добавлено, секции `environment:` в compose нет. Модели Pagination, FilterCondition, FilterGroup, FilterSpec, SortRule, TableQuery, TableColumn, CosmeticTable имеют русский docstring и description у каждого поля. Фронтенд обращается к API через общий `request` и проверяет ответ zod.
- Пересборка: `make be` 0 (2026-12-24, около 16:31 МСК). Контейнер f2b13f7d87eb…2510 (panlab-backend-backend-service-1) создан в ту же секунду, что и образ panlab-backend:latest, и ссылается на него. В `docker inspect` контейнера ID образа 5596664649ab…, в `docker image inspect` e0851aad…. Расхождение связано с containerd-снапшоттером, время создания совпадает. Адрес http://127.0.0.1:8809 из `docker compose port`. alembic current: 005_formula (head).
- Smoke на этом контейнере (временная учётная запись, 60 средств, колонки integer, boolean, справочник, текст, формула «Число*2»): /health 200. Без сессии GET и POST /query дают 401 с `detail`, /unknown даёт 400. OpenAPI содержит 28 путей, коды только 200/204/400/401. GET без параметров возвращает 50 строк, total 60, limit 50, offset 0. offset=50 даёт 10 строк, страницы не повторяются (60 уникальных из 60, в том числе при сортировке по булевой колонке с равными значениями). limit=0, limit=101, offset=-1, limit=abc, offset=99999999999 дают 400 со строковым detail. Фильтры regex, contains без учёта регистра, equals, integer gt/equals, boolean, справочник in/not_in (17+43=60), формульная колонка, «и» в группе, приоритет «и» над «или», связь групп через «и»/«или» дали ожидаемые числа. Сортировка по двум колонкам с пустыми в конце, по справочнику, по формуле, desc работает. 400 со строковым detail получены для чужой колонки, неверного типа значения, действия не по типу, плохого regex и regex длиннее 256, логики у первого условия и её отсутствия у второго, повтора колонки сортировки, чужого варианта справочника, булева значения вместо числа, 11 групп, неизвестного поля, битого JSON. PUT /query даёт 400 «Метод запроса не поддерживается». Traceback и пароли в логах за 10 минут не найдены.
- Финально: `docker inspect` показывает true healthy, GET /health отвечает 200 `{"status":"ok"}`, контейнер оставлен запущенным.
- Ограничение, не дефект: Playwright e2e (включая `e2e/filtering.spec.ts`) не запускается, chromium не стартует из-за отсутствия libnspr4.so (проверено повторно). UI подтверждён только vitest и чтением кода. Пункт 3.5 tasks.md остаётся неотмеченным, что соответствует факту.
- Замечания низкой серьёзности, без блокировки (владелец backend): фильтр и сортировка считаются в памяти по всем строкам пространства, regex без таймаута. Риск описан в design.
- Дефектов уровня FAIL не найдено.
- **Решение: PASS** по реализации в scope задачи 010 с названным ограничением e2e. Синхронизация main specs, архивация, коммит, тег и релиз не выполнялись, PASS их не разрешает.

## Завершение
### 2026-12-24
- По прямой команде пользователя: openspec archive filtering-sorting -y (specs cosmetics и table-query синхронизированы, change в archive/2026-12-24-filtering-sorting), Purpose table-query заполнен вручную, openspec validate --all --strict пройден. Playwright e2e filtering.spec.ts пройден (desktop и mobile). Релиз и tag не выполнялись; запись CHANGELOG осталась в «Не выпущено». Коммит и push в main выполнены по команде.
