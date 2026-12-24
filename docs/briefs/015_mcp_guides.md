# Бриф: 015_mcp_guides

## Общий контекст — владелец router
- Задача: `docs/tasks/015_mcp_guides.md`; change: `mcp-guides`.
- Область: `services/mcp-service`, `docs/instructions/mcp.md`, `mcp-smoke`, CHANGELOG. Backend, frontend, Makefile не менять.
- База: HEAD d94815c09b324157df94bc4679e19c109f2643cd, status: ?? docs/tasks/015_mcp_guides.md;?? openspec/changes/mcp-guides/.openspec.yaml;?? openspec/changes/mcp-guides/design.md;?? openspec/changes/mcp-guides/proposal.md;?? openspec/changes/mcp-guides/specs/agent-workflow/spec.md;?? openspec/changes/mcp-guides/specs/mcp-service/spec.md;?? openspec/changes/mcp-guides/tasks.md;
- Роли выполняет один агент последовательно (субагентов пользователь не просил), независимый gate не проводился.

## Handoff
- role: mcp; task: основная инструкция, get_guide, реестр тем
- change: mcp-guides; tasks: [1.1-2.2]; profile: QG-LITE
- write_scope: services/mcp-service/**, docs/instructions/mcp.md, .agents/skills/mcp-smoke, docs/CHANGELOG.md, docs/briefs/015_mcp_guides.md
- verify: make format, lint, test, basedpyright, make mcp, /health, точечный smoke руководств

## Planner
### Проход 1 — 2026-12-24
**Итог**: создан change mcp-guides (proposal, design, specs mcp-service и agent-workflow, tasks), `openspec validate mcp-guides --strict` → 0 → valid.

## MCP
### Проход 1 — 2026-12-24
**Итог**: реализованы реестр тем (`core/entities/guides.py`), `GuideService`, `utils/guides.py`, `api/guides.py` (`get_guide`, ресурсы, основная инструкция), алиас `get_formula_guide`, правило про UUID в `get_table_schema` и промптах, `GUIDES_DIR` и `COPY --from=docs . /app/docs` в Dockerfile. Обновлены mcp.md, mcp-smoke, CHANGELOG. Удалены `FormulaGuide`, `FormulaGuideProtocol`, `FORMULAS_GUIDE_PATH`.
**Журнал**:
- `make format lint test` (mcp-service) → 0 → 37 passed, coverage 99.89%
- `uv run basedpyright` → 0 → 0 errors
- `make mcp` → 0 → образ пересобран, контейнер healthy, `/health` ok
- Smoke на живом контейнере (тестовый пользователь, токен не записан) → `initialize` отдаёт инструкцию с правилом про UUID, `get_guide` без темы даёт оглавление, с `formulas` совпадает с `formulas.md`, неизвестная тема отклонена валидацией enum, ресурсы и алиас совпадают, токена в логах нет.
- Полный mcp-smoke записи и формул не гонялся (профиль QG-LITE, менялись только руководства и описания).
**Риски**: правило про UUID остаётся рекомендацией модели. Независимый quality_gate не проводился.

## Завершение
- 2026-12-24 по прямой команде пользователя: sync delta → main specs и архивирование (`openspec archive mcp-guides -y` → 0, `2026-12-24-mcp-guides`), версия 0.4.1, коммит, push в main и release. Независимый gate не проводился.
