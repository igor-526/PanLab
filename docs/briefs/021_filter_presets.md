# 021. Пресеты фильтров

## Router

### Итог

Постановка: docs/tasks/021_filter_presets.md. Пользователь поручил OpenSpec и реализацию.

### Журнал

- Исходный HEAD d09a5fe. Исходные untracked: docs/tasks/021_filter_presets.md и tmp/.
- SHA256 Makefile: 6817efabf45956cddb5475a1ec662c4ad1cb88d4c1720506b6c0276df5363983.
- SHA256 постановки: cf8353013b4d4d59dff430173d51c31b2abef08187ff073515e37c356a528662.
- openspec list --json → 0 → корень /srv/PanLab, активных изменений нет.

## Planner

### Итог

2026-12-27, проход 1. Подготовлен add-filter-presets, все четыре артефакта готовы, шесть спецификаций. Строгая валидация успешна.
В design.md зафиксирован общий контракт, в том числе исключение 404 для пресета по постановке, count_empty и count_false для итоговой строки.

2026-12-27, проход 2. В specs/filter-presets уточнена совместимость после правки формулы. Снимок остаётся доступным по UUID. Попытка применить недоступное правило возвращает 400 до восстановления совместимости. Проверено чтением FilterPresetService.resolve, CosmeticTableService.table и TableQueryService.predicate/order. Замечание по требованиям закрыто.

### Журнал

- openspec list --json → 0 → корень /srv/PanLab.
- openspec new change add-filter-presets → 0 → spec-driven.
- openspec status --change add-filter-presets → 0 → 4/4.
- openspec validate add-filter-presets --strict → 0 → Change 'add-filter-presets' is valid.
- Проход 2, openspec validate add-filter-presets --strict → 0 → уточнение и два сценария совместимости валидны.

## Handoff

- role — backend, backend с явной областью frontend, mcp, затем quality_gate.
- task — docs/tasks/021_filter_presets.md, все шесть сценариев.
- change — openspec/changes/add-filter-presets, проверен строго.
- tasks — backend 1.1–1.5, frontend 2.1–2.3, mcp 3.1–3.2 и 4.1 после сборок.
- profile — QG-FULL.
- write_scope — backend services/backend/**, README.md, docs/CHANGELOG.md, docs/instructions/backend.md, профильные правила HTTP и smoke.
- write_scope — frontend services/frontend/** и профильная инструкция UI. MCP services/mcp-service/**, docs/instructions/mcp.md и mcp-smoke.
- Каждый исполнитель правит только свои пункты tasks.md и свою секцию brief. Gate только Quality_gate.
- read_scope — постановка, все артефакты change для apply, правила роли и профильные проверки, исходники и тесты своей области.
- Backend от services/backend/src — api/{cosmetics,integrations,http_errors}.py, depends/{workspaces,services,repositories}.py, core/{schemas/api,services} по ресурсам cosmetic_table, table_query, cosmetic_column, cosmetic_integration, пакетам и формулам, модели и миграции.
- Frontend от services/frontend/src — features/cosmetics/{hooks,services,app,ui}, ui/table, lib/tableQuery.ts, types/table*.ts, стили и e2e.
- MCP от services/mcp-service/src — api/{tables,guides}.py, core, repositories/cosmetic_repository.py и клиент интеграционного API.
- skip — архив, выпуск, финальная синхронизация, коммит, изменение Makefile.
- acceptance — плоский снимок и пути по design.md, изоляция, 400/404, независимая pagination, сохранение порядка, откат очистки, UI и MCP по критериям 1–6.
- verify — проверки роли, frontend в браузере, полные backend smoke и mcp-smoke, make be и make mcp после правок, /health, строгая валидация. Общие прогоны согласовать через router.
- baseline — d09a5fe, постановка и tmp/ исходно untracked, контрольные суммы в Router.

## Backend

### Итог

- 2026-12-27, проход 1. Выполнены 1.1–1.5. Веб- и интеграционное API используют
  общее хранение снимков, разрешение запроса и очистку ссылок при изменениях схемы.
- Пагинация применяется после фильтрации и итогов. `preset_id` исключает прямые
  параметры выборки. `count_empty` и `count_false` доступны в итоговой строке.
- Обновлены README, CHANGELOG, эксплуатационные инструкции backend и smoke, HTTP-контракт.
- Полный unit-прогон: 235 passed, 99,07% покрытия. Format, lint и basedpyright прошли.
- Обновлённый backend проверен на PostgreSQL и через опубликованный порт. Готов к gate.

### Журнал

- `make format && make lint && make test && uv run --no-sync basedpyright` из
  `services/backend` → 0 → Ruff, mypy, flake8, pytest и basedpyright прошли.
- `make be` → 0 → образ пересобран и контейнер healthy.
- `docker inspect` и `docker image inspect` → 0 → ID контейнера
  `8297ca3ff1269a26b99e86d9fc2dc6821701e34b39997af386ab2e93cfffb479`, ID образа
  `sha256:ebc74ad3211ca49dad4677158e0f98744726938cf2a400d015cfaaec438b05a1`
  совпадает с `panlab-backend:latest`.
- `docker compose ... port backend-service 8000` → 0 → опубликован 8809.
  `docker compose ... exec -T backend-service uv run --no-sync alembic current`
  → 0 → `008_filter_presets (head)`.
- Консольный HTTP smoke на `http://127.0.0.1:8809` → 0 → OpenAPI, доступ 401,
  создание, список, чтение, переименование и удаление (200/204); имена,
  запрет подмены снимка и неверная пагинация (400); чужой воркспейс и удалённый
  UUID (404). В обоих API сверены две страницы с конфликтующими параметрами,
  порядок, одинаковые итоги, удаление варианта и колонки, откат dry-run.
  Тестовый воркспейс удалён, токен отозван, сессия закрыта.
- 19:16 МСК, `docker inspect` и `curl -fsS http://127.0.0.1:8809/health`
  → 0 → `true healthy`, 200 `{"status":"ok"}`.

## Frontend

- Добавлены селектор и модальные окна пресетов, применение UUID через веб-API и создание нового снимка из текущей выдачи. Поиск и пагинация остаются вне снимка. Строка итогов закреплена вместе с шапкой и предлагает функции по типу колонки.
- `cd services/frontend && pnpm lint` → 0. `pnpm test` → 0, 67 тестов в 12 файлах. `pnpm build` → 0, Vite сообщил о чанках свыше 500 kB.
- Исправлено поведение панели при высоте окна 320 px. В тесте переключения воркспейса проверяется отмена запроса предыдущей таблицы. При применении снимка с UUID пользовательских колонок «Наименование» остаётся первой колонкой.
- `make fe` → 0, frontend healthy, HTTP 200 на 8810. `pnpm test:e2e presets.spec.ts aggregates.spec.ts filtering.spec.ts table-loading.spec.ts workspaces.spec.ts cosmetics.spec.ts --workers=2` → 0, 18 прошли на desktop и mobile, 2 пропущены условиями платформы. Сценарий пресетов проверил создание в API, применение, порядок и состав колонок, меню, копирование и закрепление при догрузке. Пункты 2.1–2.3 выполнены.
- Исправлены оба замечания gate по frontend. Сохранение из UI фиксирует UUID всех видимых колонок по порядку отображения. Каждая пара «колонка и функция» имеет свой селектор, замена и удаление сохраняют соседние пары и их порядок. Добавление исключает уже выбранные функции, общий лимит остаётся равным десяти парам.
- После исправлений повторно прошли `pnpm lint`, `pnpm test` (67/67), `pnpm build`, `make fe`, `openspec validate add-filter-presets --strict`, `git diff --check`. На 8810 `/health` вернул 200. Повторный Playwright по тем же шести файлам дал 18 успешных тестов и 2 пропуска по платформе. Сценарий `presets.spec.ts` на desktop и mobile проверил восстановление всех колонок в сохранённом порядке после изменения порядка воркспейса, применение двух итогов для одной колонки и изменение одного с сохранением второго.

## MCP

### Итог

- Выполнены 3.1–3.2 и 4.1. MCP предоставляет список, чтение, создание, переименование и удаление пресетов. `search_cosmetics` отправляет UUID пресета и пагинацию, поддерживает `count_empty` и `count_false`.
- Схемы опубликованных инструментов сверены с инструкцией MCP. По завершении проверок токены отозваны, backend и MCP оставлены запущенными.

### Журнал

- `make format && make lint && make test && uv run basedpyright` из `services/mcp-service` и `scripts/check_summary.sh mcp` → 0 → 82 теста, покрытие 99,92%, basedpyright без замечаний. Полный вывод в `docs/briefs/logs/check-mcp.log`.
- `make mcp` → 0 → MCP на 8811, контейнер `80e38a88b2ddfca8fb2d441905613d79c1b4263f4c87ec30096bb196edb6e178`, образ `sha256:d6c9e7d285650c03e9361c7979e0f5702b91b2142a56fe0949a1e9e2c6c0c4a8`. Backend на 8809, ревизия `008_filter_presets (head)`.
- Полный MCP smoke через официальный SDK и консольный клиент → 0 → пути с токеном и Bearer, отказ без токена и со старым или неверным токеном, перевыпуск, отзыв, хранение хеша в БД и маскировка логов. Проверены руководства, ресурсы, промпты, схема и чтение 65 строк, пагинация, фильтры, запись и формулы, импорт 200 × 9, откат и удаление пакета, маршрутизация и изоляция воркспейсов.
- Повторный Playwright на пересобранном frontend 8810 после исправлений → 0 → браузер применил пресет из MCP, показал два итога одной колонки и сохранил копию. MCP прочитал копию с теми же настройками и сверил с веб-API две страницы по строкам, значениям, общему количеству и итогам. Конфликтующие параметры проигнорированы, `next_offset` равен 1 и 2. UI отразил переименование и удаление. Веб-API и инструменты вернули 404 и одинаковый текст для удалённого UUID и пресета из другого воркспейса.
- `GET /health` backend и MCP после повторного прогона → 200 `{"status":"ok"}`.

## Quality_gate

### Итог

2026-12-27, проход 1, QG-FULL, FAIL. В UI теряются итоги пресетов и порядок всех колонок при сохранении. Зафиксирован также несогласованный сценарий изменения формулы. Полный сквозной smoke и повторные статические проверки gate перенесены на исправленный набор изменений.

### Замечания

- services/frontend/src/features/cosmetics/ui/TotalCell.tsx:43 / при применении пресета с двумя допустимыми парами для одной колонки, например sum и avg, видны оба итога и редактирование одного сохраняет второй / find показывает одну пару, а обработчик удаляет все правила этой колонки / frontend.
- services/frontend/src/features/cosmetics/app/CosmeticsPage.tsx:227 / сохранение таблицы со всеми видимыми колонками фиксирует UUID и их текущий порядок, а пресеты, присланные без списка, по-прежнему означают все колонки / при показе всех колонок UI опускает список, после сохранения и перестановки колонок применение показывает новый порядок вместо сохранённого / frontend.
- services/backend/src/core/services/cosmetic_column_service.py:172, services/backend/src/core/services/cosmetic_table_service.py:210 / после правки формулы, меняющей доступность фильтра, сортировки или итогов при том же типе колонки, поведение пресета согласовано с требованием сохранить снимок / правка разрешена, но прежний пресет после неё может отвечать 400. Пример: заменить скалярную числовую формулу на формулу с sum для другой колонки, сохранив тип результата, затем применить прежний пресет с фильтром по этой колoнке / planner через router.

### Журнал

- openspec validate add-filter-presets --strict → 0 → change валиден.
- git diff --check → 0 → ошибки пробелов отсутствуют.
- git rev-parse --short HEAD и sha256sum Makefile docs/tasks/021_filter_presets.md → 0 → значения совпали с baseline.
- docker ps и curl health на 8809 и 8811 → 0 → backend и MCP healthy, оба health вернули ok.

### Повторная приёмка

2026-12-27, проход 2, QG-FULL, PASS. Все три замечания первого прохода закрыты. Браузер восстановил сохранённый порядок всех колонок и сохранил соседний итог при изменении функции. OpenSpec явно определяет 400 при временной несовместимости правил после изменения формулы и сохраняет снимок для повторного применения после восстановления совместимости.

Собственные проверки gate.

- `git diff --check` и `openspec validate add-filter-presets --strict` прошли. Все пункты `tasks.md` отмечены выполненными.
- Backend и MCP прошли проверки форматирования, lint, basedpyright и тесты. Backend: 235 тестов, покрытие 99,07%. MCP: 82 теста, покрытие 99,92%.
- Frontend прошёл lint, 67 unit-тестов и сборку. Vite предупредил о чанках свыше 500 kB. Playwright для `presets.spec.ts` прошёл на desktop и mobile.
- Независимый консольный smoke проверил MCP с токеном в пути и Bearer, отказ с неверным и отозванным токеном, маскирование логов, создание и удаление пресета, приоритет UUID над прямыми параметрами и совпадение итогов двух страниц через MCP и веб-API.
- ID образов всех трёх запущенных контейнеров совпадают с локальными тегами, контейнеры healthy. Backend и MCP вернули `{"status":"ok"}` на `/health`, frontend на 8810 отдаёт страницу. Ревизия БД `008_filter_presets (head)`.

Результаты исполнителей по журналам brief. Backend прошёл полный HTTP smoke, включая очистку ссылок и откат dry-run. MCP прошёл полный MCP smoke и сквозной сценарий создания через MCP, применения и копирования через UI, сравнения двух страниц, переименования, удаления и изоляции. Frontend сообщил 18 успешных браузерных тестов и 2 пропуска по условиям платформы.

## Завершение

- Основные спецификации синхронизированы. Change архивирован в `openspec/changes/archive/2026-12-27-add-filter-presets`.
- Описаны назначения трёх основных спецификаций с прежними заглушками. Строгая валидация основного набора прошла, 13 спецификаций.
- Коммит реализации `3379c70`. Выпуск `0.7.0` от 2026-12-27 включает пресеты и ранее подготовленный выбор колонок.
- После обновления версии `uv sync --locked` и тесты без infrastructure прошли в backend (235) и MCP (82).
