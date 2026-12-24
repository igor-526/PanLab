## 1. Backend: интеграционное API записи

- [x] 1.1 `IntegrationTokenService.authenticate(lock)`, зависимость `integration_user_for_update`; `CosmeticService.create` и `CosmeticColumnService.create` возвращают UUID; `CosmeticCellService.write`; тесты
- [x] 1.2 Схемы `core/schemas/api/integration_write.py`, `IntegrationColumnService` (колонки, варианты); unit-тесты
- [x] 1.3 `IntegrationFormulaService` (validate, create, update); unit-тесты
- [x] 1.4 Маршруты в `api/integrations.py`, фабрики `depends/services.py`; тесты: 401, изоляция, 400 с `detail`, критерии 1–5, 7, 11 задачи, обновить контрактный тест OpenAPI
- [x] 1.5 `make format`, `make lint`, `make test` (≥90%), `basedpyright`, без миграций

## 2. mcp-service: инструменты, ресурс, промпты

- [x] 2.1 `IntegrationClient` принимает 204; протоколы и репозитории строк, колонок, формул; тесты
- [x] 2.2 Модели Pydantic, сервисы строк, колонок и формул, `FormulaGuideProtocol` и чтение файла; тесты
- [x] 2.3 `api/rows.py`, `api/columns.py`, `api/formulas.py`, `api/prompts.py`, DI; тесты `tools/list` (`destructiveHint`, `readOnlyHint`), `prompts/list`, `resources/list`, сверка руководства с `formulas.md`
- [x] 2.4 `Dockerfile` и compose (`additional_contexts`), `FORMULAS_GUIDE_PATH`
- [x] 2.5 `make format`, `make lint`, `make test` (≥90%), `basedpyright`

## 3. Документация и smoke

- [x] 3.1 `docs/instructions/mcp.md`, раздел MCP в `formulas.md`, `mcp-smoke`, README, `docs/CHANGELOG.md` («Не выпущено», версия не повышается)
- [x] 3.2 `make be`, `make mcp`, `/health`; полный smoke по критериям 1–12 задачи; запись в brief
