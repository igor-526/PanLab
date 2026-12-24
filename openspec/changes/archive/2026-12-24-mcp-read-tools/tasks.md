## 1. Backend: интеграционное API чтения

- [x] 1.1 Метод репозитория строки по UUID и метод `CosmeticTableService` для одной строки с общей подготовкой колонок и формул; unit-тест: своя, чужая и несуществующая строка
- [x] 1.2 Схемы `core/schemas/api/integration_cosmetic.py` и `CosmeticIntegrationService` (проекция схемы, строки, результата запроса); unit-тесты проекции (справочник, множественный список, формула, null)
- [x] 1.3 Маршруты `schema`, `query`, `rows/{row}` в `api/integrations.py`, фабрика в `depends/services.py`; тесты: 401 без и с неверным токеном, изоляция пользователей, 400 с `detail`, совпадение с `POST /api/cosmetics/query`, OpenAPI только 200/400/401
- [x] 1.4 `make format`, `make lint`, `make test` (coverage ≥90%), `basedpyright`, без миграций

## 2. mcp-service: инструменты чтения

- [x] 2.1 Общий транспорт backend-клиента, `CosmeticRepositoryProtocol` и `CosmeticRepository`; тесты ошибок 400/401 без сети
- [x] 2.2 Pydantic-модели входов (`core/schemas/api`) и проекции (`core/schemas/projections`), `CosmeticReadService` с `next_offset`; тесты, включая сверку enum с OpenAPI backend
- [x] 2.3 `api/tables.py`: четыре инструмента и ресурс `panlab://schema`, DI; тест `list`: `readOnlyHint`, `inputSchema`, описания на английском
- [x] 2.4 `make format`, `make lint`, `make test` (≥90%), `basedpyright`

## 3. Документация и smoke

- [x] 3.1 Раздел инструментов в `docs/instructions/mcp.md`, сценарии чтения в `mcp-smoke`, README при необходимости, `docs/CHANGELOG.md` («Не выпущено», версия не повышается)
- [x] 3.2 `make be`, `make mcp`, `/health` обоих сервисов; smoke на ≥60 средствах по критериям 1–7 задачи, сравнение с `POST /api/cosmetics/query`, три вопроса через `mcp_call.py`; запись в brief

