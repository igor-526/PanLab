# Бриф задачи 018. Личные воркспейсы

## Handoff

- role: backend (включая frontend), mcp, затем quality_gate.
- task: docs/tasks/018_personal_workspaces.md, все пункты приёмки 1–7.
- change: personal-workspaces, строгая валидация успешна.
- tasks: backend 1.1–1.6 и 4.1, frontend 2.1–2.3, mcp 3.1–3.3 и 4.2.
- profile: QG-FULL.
- write_scope: backend — services/backend/**, README.md, docs/CHANGELOG.md, docs/instructions/backend.md, ## Backend.
- write_scope: frontend — services/frontend/**, docs/instructions/frontend.md, подраздел frontend в ## Backend. Генерация после готовности API.
- write_scope: mcp — services/mcp-service/**, docs/instructions/mcp.md, .agents/skills/mcp-smoke/**, ## MCP.
- write_scope: только свои флажки в openspec/changes/personal-workspaces/tasks.md узкими patch. Gate — ## Quality_gate.
- read_scope: задача, contextFiles change, профильные роли и навыки, итог предыдущих ролей. Контракт в design.md, раздел HTTP и сервисы.
- read_scope: backend — модели, миграции, seeds, auth, зависимости, API и слои пространств, профиля, знаний, косметики и интеграций, связанные тесты и инструкции.
- read_scope: frontend — app/routes и layouts, API, типы, features auth, cosmetics, knowledge, integrations, UI, тесты и e2e.
- read_scope: mcp — сервис, клиент интеграций, инструменты, руководства, тесты и инструкции, backend api/integrations и схемы. Gate — затронутые файлы и доказательства.
- skip: архивные changes, несвязанные задачи, tmp/, содержимое .env.
- acceptance: один основной, запрет удаления последнего, преемник и откат при гонках, миграция с сохранением данных, общая БЗ, две вкладки и один токен с пятью инструментами, изоляция целей.
- verify: проверки по профилю QG-FULL, backend и frontend skills, agents/mcp.md, make be и полный smoke, desktop/mobile, затем make mcp и полный mcp-smoke, /health, openspec validate personal-workspaces --strict.
- baseline: HEAD 4a295bd399cc51096e0ddbaf2ada55106662a46d, пути и SHA-256 Makefile в Router, исходные untracked docs/tasks/018_personal_workspaces.md и tmp/ сохранить.

## Router

### Проход 1

**Итог**

- Задача `docs/tasks/018_personal_workspaces.md`. Change `personal-workspaces`.
- Порядок работ — planner, backend и MCP, quality gate.
- HEAD `4a295bd399cc51096e0ddbaf2ada55106662a46d`. Исходные untracked — файл задачи и `tmp/`. Сохранить.
- Защищённые Makefile. SHA-256 корневого `6817efabf45956cddb5475a1ec662c4ad1cb88d4c1720506b6c0276df5363983`, backend и MCP `e5ad664251641a5a76d3a1308b875d399d89705e7f67bbd37fa4d8cb67cee594`, frontend `4b3d9a315075da3058934b50712e1c09089385cb818f2a6ce51bc613745b2990`.

**Журнал**

- `openspec list --json` → 0 → локальный корень /srv/PanLab, активных changes нет.

### Выпуск 0.5.0 — 2026-12-26

- Семь дельт перенесены в основные спецификации. Архив: `openspec/changes/archive/2026-12-26-personal-workspaces`.
- `openspec validate --specs` → 0 → 12 спецификаций. `uv lock --check` → 0 для backend и MCP.
- Версия backend и MCP повышена с 0.4.3 до 0.5.0. Выпуск маркируется тегом `0.5.0`.

## Planner

### Проход 1 — 2026-12-26

**Итог**

- Подготовлен personal-workspaces. Семь дельт, proposal, design и 14 задач. Профиль QG-FULL.
- Учтены уникальность workspaces.user_id, join пользователя, составные FK папок и статей, зависимости auth, клиент интеграций и маршруты UI.
- Предложены имена длиной 1–100 после trim с возможными совпадениями, query workspace_uuid и общие контракты управления для cookie и интеграций.
- Передача backend, frontend и mcp по Handoff.

**Журнал**

- `openspec instructions create --json` → 0 → корень /srv/PanLab.
- `openspec new change personal-workspaces` → 0 → spec-driven.
- `openspec status --change personal-workspaces` → 0 → 4/4 артефактов.
- `openspec validate personal-workspaces --strict` → 0 → Change 'personal-workspaces' is valid.

## Backend

### Проход 1 — 2026-12-26

**Реализация**

- Миграция `007_personal_workspaces` назначает существующее пространство основным и переносит владение базой знаний на аккаунт. В PostgreSQL на отдельной схеме переход с `006` сохранил UUID, таблицу, иерархию папок, статью со ссылкой и UUID и хэш интеграционного токена. Откат при двух пространствах оставил оба пространства и схему `007`. После удаления дополнительного пространства откат к `006` прошёл.
- Веб-API и интеграции используют общий сервис управления. Блокировка владельца сериализует запись и смену основного. Тесты проверяют вход и обновление сессии при двух пространствах, удаление основного с преемником, откат при сбое транзакции, каскад таблицы, общую базу знаний и действие прежнего токена после смены основного.
- Все маршруты таблицы принимают `workspace_uuid`. Без UUID веб-запись при нескольких пространствах даёт 400. Интеграции продолжают использовать основной. Недоступный UUID колонки для `/api/integrations/cosmetics/formulas/validate` даёт 400, синтаксическая ошибка выражения сохраняет ответ 200 с `valid=false`.

**Проверки backend**

- `make -C services/backend format`, `lint`, `test`, `uv run basedpyright` из `services/backend` → 0. 226 тестов, покрытие 99,08%, basedpyright без ошибок.
- `make be` → 0, запуск 17:44:28 МСК. Контейнер `1b2526c5d6e7a769b9b542eccd0c6d24dd698fe38be3328aa94d318653b18a`, образ `sha256:78329c03801eedb3c17dd95bf6801748f311ca349ecfe6a3804b5113577ba5fa` совпадает с `panlab-backend:latest`. Compose публикует `http://127.0.0.1:8809`. `alembic current` → `007_personal_workspaces (head)`.
- Через опубликованный порт проверены 67 операций OpenAPI, настройки регистрации, 401 без сессии, 400 для неизвестного пути и строковый `detail`. На тестовых аккаунтах прошли регистрация и дубликат, профиль, атрибуты cookies, смена пароля и отзыв старых cookies, refresh, выход и повторный вход. Запросы базы знаний подтвердили перенос, переименование, Markdown, неизменность дерева при ошибках, изоляцию аккаунтов и пакетное удаление.
- Прямые запросы к таблице подтвердили фильтры по тексту, целому, логическому значению, справочнику и формуле, группы `and` и `or`, сортировку по двум колонкам с пустыми значениями в конце и отказы по границам пагинации. Проверены защита формульной ячейки и источника, устаревший контекст, переименование источника с сохранением UUID, пересчёт, изоляция записей и отказ для записи без UUID, чужого или удалённого пространства.
- На 52 строках GET по умолчанию вернул 50, страница с `offset=50` вернула две. Пересечения UUID нет.

**Frontend и браузерный smoke**

- Типы API сверены с OpenAPI и добавлены в принятые в проекте Zod-схемы. `/cosmetics?workspace=<uuid>` закрепляет выбор вкладки. Без параметра маршрут открывает основной. UUID включён в запросы и ключи таблицы, а при переключении создаётся новый экземпляр страницы. Управление воркспейсами открывается после завершения редактирования или сохранения, чтобы создание сразу переводило в новый воркспейс.
- `make -C services/frontend format`, `lint`, `test`, `build` → 0, 62 теста. `make fe` → 0, запуск 17:56:50 МСК. Контейнер `24c79c5fffe09209b21a4441e87a78c421291288cef44501b763309d895ea2c8`, образ `sha256:443c8abe3d8d0d822190ca36497be3d79c099c76a1feb146ae6adde29a560797` совпадает с `panlab-frontend:latest`. Compose публикует `http://127.0.0.1:8810`.
- `pnpm exec playwright test --workers=2` → 0, 26 сценариев desktop и mobile. Проверены редактор и незавершённое сохранение, отложенный GET прежней таблицы, отложенная запись при смене основного в соседней вкладке, новый вход, общая статья, недоступный UUID после удаления, конкурентное удаление и назначение основного. Проверки существующих возможностей прошли, в том числе гонка изменения справочника и сохранения ячейки, два сохранения одной ревизии формулы и перевыпуск MCP-токена из интерфейса.
- Итог в 17:57:41 МСК. Оба контейнера `true healthy`, `GET http://127.0.0.1:8809/health` → 200 с `{"status":"ok"}`, `GET http://127.0.0.1:8810/` → 200.

### Повторная проверка теста интеграций — 2026-12-26

- В `integrations.spec.ts` ожидание после регистрации учитывает канонический URL с UUID воркспейса. В frontend больше нет ожиданий пути `/cosmetics` с концом строки.
- `pnpm exec prettier --check e2e/integrations.spec.ts` → 0. Полный `pnpm exec playwright test --workers=2` → 0, 26 сценариев включая интеграции на desktop и mobile. В 17:59:46 МСК frontend `/` и backend `/health` вернули 200.

## MCP

### Проход 1 — 2026-12-26

**Итог**

- Реализованы пять инструментов управления пространствами и интеграционный клиент.
- Все 20 инструментов таблицы принимают явный UUID. Дочерние запросы при изменении формулы используют тот же UUID. Без UUID составные формульные вызовы определяют основной через `/api/integrations/me` один раз, одношаговые полагаются на backend.
- Обновлены основная инструкция, промпты, `get_guide("workspaces")`, эксплуатационная инструкция и сценарии mcp-smoke.
- Проверены схемы, передача параметров и ошибок, изоляция цели между вызовами и закрепление цели составной операции. 68 тестов, покрытие MCP 99,91%.
- Полный mcp-smoke пройден на пересобранных сервисах. Один токен выполнил все пять операций управления, чтение и запись в двух таблицах, смену основного и формульную запись. Проверены отказы для удалённой и чужой цели, отсутствие преемника и запрет удаления последнего. Удаление основного с преемником сохранило оставшуюся таблицу и общую статью базы знаний.
- Регрессионный smoke проверил path и Bearer, перевыпуск и отзыв токена, инструкции, промпты и ресурсы, типы колонок, фильтры и пагинацию на 65 строках, формулы с агрегатами и зависимостями, импорт 200 строк по 9 ячеек, предварительный просмотр удаления и откат пакета. В PostgreSQL проверен формат хэшей, в логах сервисов проверено маскирование пути и отсутствие значений выданных токенов.

**Журнал**

- `scripts/check_summary.sh mcp` → 0 → format, lint, test, basedpyright. Полный вывод в `docs/briefs/logs/check-mcp.log`.
- `make mcp` → 0 → контейнер пересобран и healthy.
- `mcp_call.py` через `uv run --project services/mcp-service python` → 0 для path и Bearer, 1 для неверного, перевыпущенного и отозванного токена. Для серийных вызовов использован временный клиент на том же SDK MCP, оба прогона → 0. Логи результатов `/tmp/panlab-018-mcp-smoke.log` и `/tmp/panlab-018-mcp-regression.log`.
- Итоговый `GET /health` → 200 на backend и MCP, оба контейнера запущены и healthy. `alembic current` → `007_personal_workspaces (head)`.

## Quality_gate

### Проход 1 — 2026-12-26

**Итог**

- QG-FULL. Требуется доработка веб-интерфейса.
- Проверено независимо: строгая валидация OpenSpec, исходный HEAD и SHA-256 всех Makefile, отсутствие ошибок diff, проверки backend и MCP, HTTP 200 обоих /health.
- В браузере на опубликованном frontend задержано сохранение строки, создан воркспейс и затем отпущено сохранение. Новый воркспейс есть в списке, но после завершения сохранения URL по-прежнему указывает на исходную таблицу.
- Отчёт исполнителя MCP отдельно фиксирует успешные пересборку и полный smoke. После исправления нужен повторный проход.

**Замечания**

- `services/frontend/src/features/cosmetics/app/CosmeticsWorkspacePage.tsx`, `useBlocker` и callback создания / ожидалось: создание открывает новую таблицу с возможностью сохранить правки исходной таблицы либо отменить переход / наблюдалось: создание успешно, переход блокируется текущим сохранением и цель теряется, автоматический переход или явное продолжение отсутствуют / владелец: backend (frontend).

**Журнал**

- `openspec validate personal-workspaces --strict` и `git diff --check` → 0.
- `scripts/check_summary.sh backend` → 0 → 226 тестов, format/lint/basedpyright прошли.
- `scripts/check_summary.sh mcp` → 0 → 68 тестов, format/lint/basedpyright прошли.
- Собственный браузерный сценарий → дефект подтверждён. `GET /health` → 200 для backend и MCP.

### Проход 2 — 2026-12-26

**Итог**

- Исправление открытия управления при незавершённом сохранении подтверждено. После окончания сохранения создание открывает пустую таблицу.
- Независимо выполнены четыре целевых E2E для desktop/mobile и оба MCP smoke. Миграция `007_personal_workspaces (head)` в запущенном backend.
- Полный Playwright обнаружил гонку в ожидании URL в тесте интеграций. QG-FULL требует исправления.

**Замечания**

- `services/frontend/e2e/integrations.spec.ts:14` / ожидалось: тест после регистрации ждёт канонический URL таблицы с UUID / наблюдалось: тест ждёт временный `/cosmetics` без query, при быстрой канонизации падает. Независимый полный Playwright завершился с 25 passed, 1 failed на mobile / владелец: backend (frontend).

**Журнал**

- Целевой Playwright на опубликованном frontend → 0 → 4 passed.
- Полный Playwright на опубликованном frontend → 1 → 25 passed, 1 failed.
- Повтор MCP lifecycle и regression через опубликованные порты → 0 → управление, изоляция, формулы, пакеты, path/Bearer, перевыпуск и маскирование.
- `openspec validate personal-workspaces --strict` и `git diff --check` → 0.

### Проход 3 — 2026-12-26

**Итог**

- QG-FULL — PASS. Оба замечания закрыты. Полный независимый браузерный прогон после исправления ожидания URL — 26/26 desktop и mobile.
- Подтверждены результаты предыдущих независимых прогонов backend и MCP: 226 и 68 тестов, покрытие выше порога 90%, MCP lifecycle и regression через опубликованные порты. В бекенде также проверены 67 операций опубликованной OpenAPI и актуальная миграция.
- Проверены доказательства исполнителя о миграции данных с ревизии 006, отказе downgrade при двух воркспейсах, последующем успешном downgrade при одном и API smoke.
- Запущенные образы совпали с тегами локальных сборок. Все три контейнера healthy. HTTP 200 на backend и MCP `/health`, а также на корневом URL frontend.
- OpenSpec валиден и все 14 задач отмечены выполненными. HEAD, контрольные суммы Makefile и исходные untracked пути совпадают с baseline.

**Журнал**

- `pnpm exec playwright test --workers=2 --output=/tmp/panlab-gate018-final-playwright` → 0 → 26 passed.
- `openspec validate personal-workspaces --strict`, `git diff --check` → 0.
- `docker exec panlab-backend-backend-service-1 /app/.venv/bin/alembic current` → 0 → `007_personal_workspaces (head)`.
- Проверка опубликованной OpenAPI → 0 → 67 операций, подтверждены маршруты воркспейсов, косметики и базы знаний.
