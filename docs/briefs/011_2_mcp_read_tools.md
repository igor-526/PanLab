# Бриф: 011_2_mcp_read_tools

## Общий контекст — владелец router
- Задача: `docs/tasks/011_2_mcp_read_tools.md`; change: `mcp-read-tools`.
- Область: чтение таблицы косметики (backend `/api/integrations/cosmetics` и инструменты mcp-service). Запись не входит.
- Исходная база: HEAD cbae7ea; в дереве чужой dirty diff (agents, skills, docs, scripts, tmp) — сохраняется.
- Пользователь поручил «планирование и реализацию»; один агент выполняет роли последовательно без субагентов.

## Router
### Проход 1 — 2026-12-24
- Маршрут: router → planner → backend → mcp → quality_gate (самопроверка, независимый gate не изображается).

## Planner
### Проход 1 — 2026-12-24
**Итог**
- Создан change `mcp-read-tools` (proposal, design, specs integration-api / mcp-service / agent-workflow, tasks).
- `openspec validate mcp-read-tools --strict` → 0 → valid.
- Расхождение задачи с backend: в задаче `eq`, `one_of`, `not_one_of`; в backend `equals`, `in`, `not_in`, `is`. В описаниях инструментов используются значения backend.
- Вопросов к пользователю нет.

## Handoff
- role: backend затем mcp
- task: инструменты чтения таблицы косметики
- change: mcp-read-tools; tasks: 1.1–3.2
- profile: QG-FULL (новые маршруты и публичная OpenAPI)
- write_scope: services/backend/**, services/mcp-service/**, .agents/skills/mcp-smoke, docs/instructions/mcp.md, docs/CHANGELOG.md, README, этот brief
- read_scope: openspec/changes/mcp-read-tools/{design.md,specs,tasks.md}, cosmetic_table_service.py, api/integrations.py, mcp-service/src
- skip: frontend, миграции, остальные задачи этапа 011
- acceptance: критерии 1–8 из docs/tasks/011_2_mcp_read_tools.md
- verify: make format/lint/test, basedpyright, make be, make mcp, /health, mcp-smoke на ≥60 средствах
- baseline: HEAD cbae7ea

## Backend
### Проход 1 — 2026-12-24
**Итог**
- Backend: `CosmeticRepository.one`, `CosmeticTableService.row/columns` (общий `_layout` с `table`), `CosmeticIntegrationService`, схемы `integration_cosmetic.py`, маршруты `/api/integrations/cosmetics/{schema,query,rows/{row}}`, тесты `test_integration_cosmetics.py`. Миграций нет.
- `make format`, `make lint`, `make test` → 0: backend 162 passed, coverage 99.09%; basedpyright backend 0 errors.


## MCP
### Проход 1 — 2026-12-24
**Итог**
- mcp-service: `api/tables.py` (4 инструмента, ресурс `panlab://schema`), `api/errors.py`, `CosmeticReadService`, `CosmeticRepository` и общий `IntegrationClient`, модели запроса и проекции, enum фильтра. `make test` → 0: 23 passed, coverage 99.76%; basedpyright 0 errors.
- `make be`, `make mcp` → 0, оба контейнера healthy (8809, 8811), /health 200.
- Smoke на 65 средствах (скрипт /tmp, вывод в `docs/briefs/logs/011_2_mcp_read_tools.log`): схема совпала с `GET /api/cosmetics`; 14 сценариев search_cosmetics (все типы колонок, and/or, регулярное выражение, in/not_in, формула, сортировка по двум колонкам с пустыми в конце) совпали с `POST /api/cosmetics/query` по total и порядку UUID; страницы 50+15 не пересекаются; ошибки `limit` 0/101 и `offset` -1, чужой UUID колонки, неверное значение, недопустимое действие, чужая строка дают код 1 с текстом; неверный токен отказ; второй пользователь видит 0 строк; Bearer работает; токен в логах обоих контейнеров 0 вхождений.
- Отклонения: ошибка границ страницы имеет текст backend «Проверьте формат и полноту данных запроса» (общий текст валидатора). Названия действий в описании инструмента — значения backend (`equals`, `in`, `not_in`, `is`).
- Документация: `docs/instructions/mcp.md`, README, CHANGELOG, сценарии чтения в `mcp-smoke`. tasks.md отмечены. `openspec validate mcp-read-tools --strict` → 0.
- Ограничения: независимый quality_gate не запускался, субагентов нет; коммит, архивация и релиз не выполнялись.

## Quality_gate
### Проход 1 — не выполнялся
- Независимого прохода нет: пользователь не просил субагентов. PASS не заявляется.

