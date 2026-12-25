# Бриф: 017_formula_aggregates

## Общий контекст — владелец router
- Задача: `docs/tasks/017_formula_aggregates.md`; changes: `formula-aggregates` (1-й), `formula-references` (2-й).
- Только планирование, реализация не начата. Порядок: после `mcp-batch-actions` (016) и `formula-aggregates`, затем `formula-references`.
- База: HEAD e805a9dc4b22ef05eba14b0f210ea88993348489, грязное дерево из 24 путей (чужие правки сохранены). Makefile sha256: Makefile 6817efab…3983, services/backend/Makefile e5ad6642…e594.

## Handoff
- role: backend (1.x, 2.x), затем mcp (3.x), frontend по явной выдаче (4.x), затем quality_gate
- task: агрегаты формул (formula-aggregates), затем ссылки на формулы (formula-references)
- change: formula-aggregates; tasks: [1.1-5.1]; следующий change: formula-references [1.1-5.1]; profile: QG-FULL
- write_scope: services/backend/**, services/mcp-service/**, services/frontend/src/features/cosmetics/**, docs/instructions/{formulas,mcp,backend-cosmetics}.md, .agents/skills/{formulas,mcp-smoke}, README, docs/CHANGELOG.md, docs/briefs/017_formula_aggregates.md
- read_scope: design.md и specs/* своего change; core/services/formula_service.py, cosmetic_table_service.py, cosmetic_column_service.py, cosmetic_batch_service.py; frontend FormulaEditor.tsx, useFormulaDraft.ts
- skip: Makefile, auth, knowledge, миграции (не нужны)
- acceptance: docs/tasks/017 «Приёмка»; пороги и лимиты из design.md (5000 строк, 10 агрегатов, глубина 8, 50 формул, +300 мс на 1000 строк)
- verify: make be, make mcp, /health, smoke, UI на компьютере и телефоне, check_summary backend/mcp, frontend тесты
- baseline: HEAD выше

## Planner
### Проход 1 — 2026-12-24
**Итог**
- Задача разделена на два change: агрегаты над обычными колонками, затем ссылки на формулы (граф, цикл, пакеты).
- Решения: область агрегата — фильтр без страницы и сортировки; лимит 5000 строк на область, иначе ошибка агрегата; пустые не входят; ошибки строк у обычных колонок невозможны, а для агрегата над формульной колонкой (formula-references) принята ошибка агрегата с указанием строки; фильтр по агрегатной колонке запрещён; итоги колонки (`totals`) только при фильтре; `join` и сортировка не сочетаются; миграций нет.
- Без фильтра агрегат считается по всей таблице при каждом чтении (в пределах лимита), пометки «нужен пересчёт» нет.
- Допущения для проверки пользователем: лимит 5000, порог +300 мс, глубина 8 и 50 формул, итоги не через MCP.
- `openspec validate formula-aggregates --strict` → valid; `openspec validate formula-references --strict` → valid (INFO: MODIFIED table-query применим после архивации первого change).
- Реальных открытых вопросов нет.
**Журнал**
- Прочитан formula_service, cosmetic_table_service, cosmetic_column_service, спецификации cosmetics, table-query, integration-api, mcp-service, change mcp-batch-actions.

## Backend
### Проход 1 — 2026-12-24 (backend, mcp, один агент последовательно, независимый gate не проводился)
**Итог**
- change `formula-aggregates`: выполнены 1.1–3.3 и 5.1 без UI. Задачи 4.1 и 4.2 (frontend) не выполнялись, `formula-references` не начат.
- Backend: агрегаты в `formula_service.py`, область по фильтру и `totals` в `cosmetic_table_service.py`, `aggregates` в preview и validate, схемы. Миграций нет.
- MCP: `search_cosmetics(totals)`, `aggregates` в validate/create/update, описания, руководство `formulas.md`, `mcp.md`, `backend-cosmetics.md`, skills formulas и mcp-smoke, CHANGELOG.
- check_summary backend: format/lint/test 215 passed, покрытие 99%, basedpyright 0. mcp: 42 passed, покрытие 99.9%, basedpyright 0.
- `make be` → 0, `make mcp` → 0, /health обоих → ok (backend :8809, mcp :8811). Frontend vitest 58 passed (UI не менялся).
- Smoke через mcp_call.py (сценарий 8a): sum=100, доли 0.1/0.3/пусто/0.6, фильтр цена≤30 с totals sum=40, count=2, avg=20, доли 0.25/0.75 при limit=1, totals без фильтра — отказ, фильтр по агрегатной колонке — отказ, удаление источника — отказ с названием «Доля», правка цены пересчитала доли.
- Производительность на контейнере (964 строки, GET limit=100): ~17 мс при одном и при трёх агрегатах, порог +300 мс соблюдён.
- Допущение: порядок join совпадает с порядком таблицы, а не с сортировкой запроса (область считается до сортировки). Не проверялось: UI на компьютере и телефоне, Playwright.
**Журнал**
- make be → 0; make mcp → 0; check_summary backend/mcp → 0; vitest → 0.

### Проход 2 — 2026-12-25 (backend, mcp, frontend, один агент последовательно, независимый gate не проводился)
**Итог**
- `formula-aggregates` 4.1–4.2 и `formula-references` 1.1–5.1 выполнены, все задачи обоих change отмечены.
- Backend: `FormulaService.plan` (граф, цикл с цепочкой, глубина 8, 50 формул, агрегат над агрегатом), вычисление по графу в `CosmeticTableService`, `formula_sources` включает формулы, `dependencies`/`warnings`, `col_id("@алиас")` в пакетах, удаление с перечнем всех зависимых.
- MCP: `dependencies` и `warnings` в validate/create/update, описания, промпт, схема, руководства.
- Frontend: источники с ƒx, зависимости, агрегаты и предупреждения в предпросмотре, `TotalsRow` только при фильтре, справка `/formulas.html`, e2e `aggregates.spec.ts`.
- check_summary backend: 223 passed, покрытие 99%, mypy/flake8/basedpyright чисто. mcp: 43 passed. vitest 62 passed, eslint, prettier, tsc чисто.
- `make be`, `make mcp`, `make fe` → 0, /health ok. Playwright aggregates, cosmetics, filtering, formulas на desktop и mobile → 8+2 passed.
- Smoke через mcp_call.py: цепочка и пакет по алиасам (значения 2.0/3.0, Дороже False/True), цикл с цепочкой, отказ удаления «За мл», «Дороже», сценарий агрегатов и totals повторён на пересобранных контейнерах.
**Наблюдения и отклонения**
- Окружение: контейнер mcp не достигал backend по сети panlab-backend_default (таймауты между контейнерами, права на iptables отсутствуют). Для smoke mcp запущен с BACKEND_URL=http://host.docker.internal:8809 через временный override /tmp/mcp-override.yml, файлы проекта не менялись. После обычного `make mcp` контейнер снова указывает на backend-service и до исправления сети не достаёт backend.
- Побочный эффект: `formula_context` теперь меняется после создания, переименования и удаления формулы, старые черновики один раз устаревают.
- Агрегат над формулой с ошибкой строки даёт ошибку агрегата (весь столбец, зависящий от него, пуст с ошибкой). Это принятое правило, не пропуск.

## Завершение и выпуск
### Проход 1 — 2026-12-25 (по прямой команде пользователя)
- Синхронизация и архивирование: `openspec archive formula-aggregates -y` и `formula-references -y` → 0. Для второго change пришлось дополнить delta table-query сценарием «Сортировка», иначе архив отказывал. Активных change нет, main specs обновлены.
- Версия 0.4.2 → 0.4.3 в pyproject и uv.lock backend и mcp-service, CHANGELOG перенесён в «0.4.3 — 2026-12-25».
- check_summary backend (223 passed) и mcp (43 passed) после bump → 0.
- Независимый gate не проводился, PASS отсутствует. Выпуск выполнен по явной команде пользователя.
- Коммит, тег и push — см. сообщение пользователю.
