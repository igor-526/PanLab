## Why

Задача `docs/tasks/015_mcp_guides.md`. Агент через MCP показывает пользователю UUID, хотя они нужны только инструментам. Сервер отдаёт клиенту одну строку `instructions`, а руководств будет много, и перечислять их в описании каждого инструмента нельзя. Нужна короткая основная инструкция, по которой агент сам откроет нужное руководство.

## What Changes

- mcp-service: основная инструкция в `instructions` (правила, включая «UUID пользователю не показывать», порядок работы, список тем из реестра).
- Инструмент `get_guide(topic)` с enum тем, оглавление без темы, ошибка со списком тем для неизвестной. Реестр тем в одном месте, первая тема `formulas`.
- Ресурсы `panlab://guides` и `panlab://guides/{topic}`, ресурс `panlab://formulas/guide` сохраняется.
- `get_formula_guide` остаётся устаревшим алиасом `get_guide("formulas")`.
- Правило про UUID и подсказка про `get_guide()` дублируются в `get_table_schema` и промптах.
- Образ копирует `docs/instructions`, настройка `GUIDES_DIR` заменяет `FORMULAS_GUIDE_PATH`.
- Документация `mcp.md`, скилл `mcp-smoke`, CHANGELOG, тесты.
- Не входят: изменение ответов инструментов, backend, frontend, новые темы кроме `formulas`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `mcp-service`: основная инструкция, `get_guide`, ресурсы руководств, алиас, образ.
- `agent-workflow`: сценарии smoke для руководств.

## Impact

- `services/mcp-service`: `main.py`, `api/guides.py` (новый), `api/formulas.py`, `api/tables.py`, `api/prompts.py`, сервис и реестр руководств, `settings.py`, `Dockerfile`, тесты. Compose не меняется (контекст `docs` уже есть).
- Контракт backend и миграции не затронуты, профиль QG-LITE с `make mcp` и точечным smoke.
