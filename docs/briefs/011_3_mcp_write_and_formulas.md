# Бриф: 011_3_mcp_write_and_formulas

## Общий контекст — владелец router
- Задача: `docs/tasks/011_3_mcp_write_and_formulas.md`; change: `mcp-write-and-formulas`.
- Область: запись таблицы косметики и формулы (backend `/api/integrations/cosmetics` и инструменты, ресурс и промпты mcp-service). UI не входит.
- Исходная база: HEAD cbae7ea; в дереве чужой dirty diff (agents, skills, docs, frontend, scripts, tmp) сохраняется.
- Пользователь поручил «планирование и реализацию»; один агент выполняет роли последовательно без субагентов (субагенты не запрошены).

## Router
### Проход 1 — 2026-12-24
- Маршрут: router → planner → backend → mcp → quality_gate (самопроверка, независимый gate не изображается).

## Planner
### Проход 1 — 2026-12-24
**Итог**
- Создан change `mcp-write-and-formulas` (proposal, design, specs integration-api / mcp-service / agent-workflow, tasks).
- `openspec validate mcp-write-and-formulas --strict` → 0 → valid.
- Решения: ячейки и колонки адресуются UUID, контекст и ревизию формулы подставляет backend; создание возвращает `{uuid}`; `valid` в проверке формулы означает «можно сохранить», ошибки вычисления в строках идут в `errors`; руководство по формулам копируется в образ через `additional_contexts`.
- Вопросов к пользователю нет.

## Handoff
- role: backend затем mcp
- task: запись таблицы косметики и формулы через MCP
- change: mcp-write-and-formulas; tasks: 1.1–3.2
- profile: QG-FULL (новые маршруты, публичная OpenAPI, контракт /api/integrations)
- write_scope: services/backend/**, services/mcp-service/**, .docker-compose/docker-compose.mcp.yml, .agents/skills/mcp-smoke, docs/instructions/{mcp,formulas}.md, docs/CHANGELOG.md, README, этот brief
- read_scope: openspec/changes/mcp-write-and-formulas/{design.md,specs,tasks.md}, cosmetic_*_service.py, api/integrations.py, mcp-service/src
- skip: frontend, миграции, пакетные операции
- acceptance: критерии 1–12 из docs/tasks/011_3_mcp_write_and_formulas.md
- verify: make format/lint/test, basedpyright, make be, make mcp, /health, полный mcp-smoke
- baseline: HEAD cbae7ea

## Backend
### Проход 1 — 2026-12-24
**Итог**
- Маршруты записи `/api/integrations/cosmetics` (строки, ячейки по UUID, колонки, порядок, закрепление, варианты, `formulas/validate`, `columns/formula`, `columns/{column}/formula`), зависимость `integration_user_for_update` (блокировка пользователя).
- Новые: `IntegrationColumnService`, `IntegrationFormulaService`, схемы `integration_write.py`. Правки: `CosmeticService.create` и `CosmeticColumnService.create` возвращают UUID, `CosmeticCellService.write`, `IntegrationTokenService.authenticate(lock)`.
- Тесты `test_integration_write.py`, обновлены контрактные тесты OpenAPI. `make format/lint/test` → 0: backend 169 passed, coverage 99.16%; basedpyright 0 errors. Миграций нет.
- Решения: `valid=false` и при ошибке вычисления в строке превью; `update` колонки частичный, явный null снимает заливку.

## MCP
### Проход 1 — 2026-12-24
**Итог**
- mcp-service: `api/{rows,columns,formulas,prompts}.py` (14 новых инструментов, ресурс `panlab://formulas/guide`, 3 промпта), сервисы `Row/Column/FormulaService`, репозитории, протоколы, схемы, `FormulaGuide` (читает файл из образа). Dockerfile и compose: `additional_contexts: docs` копирует `formulas.md` в `/app/docs`.
- `make format/lint/test` → 0: mcp 33 passed, coverage 99.88%; basedpyright 0 errors.
- `make be`, `make mcp` → 0, контейнеры healthy, /health 200 (8809, 8811).
- Smoke скриптом /tmp (вывод в `docs/briefs/logs/011_3_mcp_write_and_formulas.log`): все проверки критериев 1–11 OK (12 строк, 8 типов ячеек, ошибки, справочник, порядок/закрепление, руководство == formulas.md, validate без изменений, сложный сценарий с пересчётом, оба примера formulas.md, удаление и отказ для источника формулы, изоляция пользователей). Токен в логах 0 вхождений.
- Отклонение от задачи: формула не может читать другие формульные колонки (правило backend), поэтому вспомогательные колонки в сложном сценарии и промпте — обычные, их заполняет агент. `create_formula_column` не создаёт колонку при ошибке разбора, а ошибки вычисления в отдельных строках возвращает в `warnings`.
- Документация: `mcp.md`, `formulas.md`, README, CHANGELOG, `mcp-smoke`. tasks.md отмечены. `openspec validate mcp-write-and-formulas --strict` → 0.
- Не выполнялось: независимый gate, субагенты, коммит, архивация, релиз. `mcp_call.py` не применялся, smoke шёл через клиентскую библиотеку `mcp` напрямую.

## Quality_gate
### Проход 1 — не выполнялся
- Независимого прохода нет: субагенты не запрашивались. PASS не заявляется.
