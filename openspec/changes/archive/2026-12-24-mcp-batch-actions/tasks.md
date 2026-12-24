## 1. Backend

- [x] 1.1 Схемы операций пакета (`op`, ссылки `ref`, `as`, `dry_run`, `expected_affected`), лимиты и `BATCH_TIMEOUT_SECONDS` в настройках
- [x] 1.2 `CosmeticBatchService`: разбор ссылок, делегирование сервисам одиночных операций, `dry_run` с откатом, отчёт с индексом операции, таймаут с откатом
- [x] 1.3 Операции по фильтру: выбор UUID через `CosmeticTableService`, `affected` и образцы, проверка `expected_affected`
- [x] 1.4 Маршруты `/batch`, `/batch/destructive`, `/rows/get`, DI, массовые методы репозиториев при необходимости
- [x] 1.5 Тесты: атомарность, ссылки, лимиты, `dry_run`, проверка состояния перед повтором, изоляция, паритет проверок с одиночными операциями
- [x] 1.6 `make be`, `/health`

## 2. mcp-service

- [x] 2.1 Схемы, репозиторий и сервис пакетов, `get_cosmetics`
- [x] 2.2 Инструменты `apply_batch`, `apply_destructive_batch` с описаниями и аннотациями
- [x] 2.3 Тема `batch` в реестре руководств, упоминание в основной инструкции, обновление промптов `fill_table`
- [x] 2.4 Тесты mcp-service (tools/list, ошибки с индексом, аннотации)
- [x] 2.5 `make format lint test`, `basedpyright`, `make mcp`, `/health`

## 3. Документация и проверка

- [x] 3.1 `docs/instructions/mcp.md`, `docs/instructions/backend-cosmetics.md`, `mcp-smoke`, `docs/CHANGELOG.md`
- [x] 3.2 Smoke: импорт 200×10 за ≤ 5 вызовов, схема+справочники за 2, предпросмотр и массовое удаление, ошибка с индексом

