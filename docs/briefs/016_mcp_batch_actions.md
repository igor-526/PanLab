# Бриф: 016_mcp_batch_actions

## Общий контекст — владелец router
- Задача: `docs/tasks/016_mcp_batch_actions.md`; change: `mcp-batch-actions`.
- База: HEAD e805a9dc4b22ef05eba14b0f210ea88993348489, status: ?? docs/tasks/016_mcp_batch_actions.md, ?? docs/tasks/017_formula_aggregates.md.
- Роли выполняет один агент последовательно, независимый gate не проводился.

## Handoff
- role: backend (задачи 1.x), затем mcp (2.x, 3.x)
- task: пакетные действия над основной таблицей
- change: mcp-batch-actions; tasks: [1.1-3.2]; profile: QG-FULL
- write_scope: services/backend/**, services/mcp-service/**, docs/instructions/mcp.md, docs/instructions/backend-cosmetics.md, .agents/skills/mcp-smoke, docs/CHANGELOG.md, docs/briefs/016_mcp_batch_actions.md
- read_scope: design.md, specs/integration-api, specs/mcp-service; api/integrations.py, core/services/cosmetic_*.py, integration_*.py
- skip: frontend, Makefile
- acceptance: см. docs/tasks/016 «Приёмка»
- verify: make be, make mcp, /health, smoke, check_summary backend/mcp
- baseline: HEAD выше

## Planner
### Проход 1 — 2026-12-24
**Итог**: создан change mcp-batch-actions (proposal, design с инвентаризацией и решением (в), specs integration-api и mcp-service, tasks). Выбрано: универсальные `apply_batch` и `apply_destructive_batch` плюс `get_cosmetics`, атомарная транзакция, `dry_run`, `expected_affected`, без дедупликации.

## Решения пользователя (проход 2)
Лимиты 50 операций, 250 строк, 3000 ячеек приняты. Дедупликации нет, создаётся всё, что скажет агент. `expected_affected` обязателен и для `delete_rows` по списку. Только атомарный режим. Одиночные инструменты остаются.

Проход 3: `batch_id` не нужен, `delete_columns` без `expected_affected`, таймаут 30 с добавлен. Открытых вопросов нет.

## Открытые вопросы (закрыты)
1. Повтор после потери ответа может создать дубли. Принято: агент сверяет состояние чтением, это описано в руководстве `batch`. Нужна ли дополнительная защита (например, необязательный `batch_id` для кратковременной идемпотентности в памяти backend)? Принято: нет.
2. `delete_columns` без `expected_affected` (достаточно `dry_run`). Требовать число и для колонок?
3. Пакет держит блокировку пользователя на всё время выполнения, таймаут не вводится. Нужен ли лимит времени (например, 30 с с откатом)?

## Backend
### Проход 1 — 2026-12-24
**Итог**: `CosmeticBatchService` (делегирует сервисам одиночных операций), маршруты `/batch`, `/batch/destructive`, `/rows/get`, схемы `integration_batch.py`, SAVEPOINT через `TransactionProtocol`, `BATCH_TIMEOUT_SECONDS`. Тела операций разбираются в сервисе, чтобы ошибка содержала индекс операции.
**Журнал**:
- `scripts/check_summary.sh backend` (format, lint, test, basedpyright) → 0 после правки test_http_contract → 179 passed, coverage 99.14%
- `make be` → 0 → контейнер healthy, `/health` ok

## MCP
### Проход 1 — 2026-12-24
**Итог**: `apply_batch`, `apply_destructive_batch`, `get_cosmetics`, тема `batch` (`docs/instructions/batch.md`), правка основной инструкции, mcp.md, backend-cosmetics.md, mcp-smoke, CHANGELOG.
**Журнал**:
- `scripts/check_summary.sh mcp` → 0 → 40 passed, coverage 99.90%, basedpyright 0 errors
- `make mcp` → 0 → healthy
- Smoke на живых контейнерах (тестовый пользователь): схема из 10 колонок за 1 вызов, 200 строк × 9 ячеек за 1 вызов, чтение `get_cosmetics`, предпросмотр удаления (affected=50, 5 образцов), отказ без `expected_affected`, удаление 50, ошибка «Операция #1», токена в логах нет.
**Риски**: независимый quality_gate не проводился. Лимит времени покрыт тестом, на PostgreSQL под нагрузкой не измерялся. Псевдонимы действуют внутри одного пакета.

## Завершение
- 2026-12-24 по прямой команде пользователя: sync delta → main specs и архивирование (`openspec archive mcp-batch-actions -y` → 0, `2026-12-24-mcp-batch-actions`), версия 0.4.2, коммит, push в main и release. Независимый gate не проводился. Файлы задачи 017 и changes formula-* в коммит не включены.
