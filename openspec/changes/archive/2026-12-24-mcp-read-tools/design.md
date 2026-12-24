## Context

Таблица строится в `CosmeticTableService.table` (`services/backend/src/core/services/cosmetic_table_service.py`): колонки с наименованием (нулевой UUID), формулы вычисляются на лету, фильтр и сортировка идут над вычисленными значениями. Ответ UI адресует ячейки по ключам колонок, LLM нужны только UUID. `mcp-service` пока имеет `BackendRepository` с одним методом `me` и общим `_get` (маппинг 400/401).

## Goals / Non-Goals

**Goals:** тонкие маршруты чтения; один источник фильтрации и сортировки; компактный формат для LLM; инструменты со схемой входа из Pydantic.
**Non-Goals:** запись, формулы-инструменты, UI, кэширование, новые миграции.

## Decisions

1. **Backend-сервис.** Новый `CosmeticIntegrationService` (`core/services/cosmetic_integration_service.py`) зависит от `CosmeticTableService` и строит проекцию из `CosmeticTable`, а не повторяет фильтр и сортировку. Маршруты `api/integrations.py` используют `integration_user` и вызывают только этот сервис.
2. **Схема.** `GET .../schema` возвращает колонки в порядке таблицы с наименованием первой: `uuid`, `title`, `type`, `editable`, `pinned`, `multiple`, `options` (`{uuid, label}`), `formula` (`{expression, revision}`, null для обычных). Стили, ширины, ключи и `operators` не передаются. Схема строится из того же чтения колонок, что `GET /api/cosmetics`, состав совпадает.
3. **Строка.** `{uuid, name, cells}`: `cells` содержит все колонки кроме наименования по UUID колонки (пустые — null). Значение справочника — `{uuid, label}`, при `multiple` — список таких объектов. Время в UTC как в таблице. `endpoints` и `formula_issues` не передаются.
4. **Запрос.** `POST .../query` принимает `TableQuery`, отвечает `{total, rows}`. Лимит 1–100, offset ≥ 0 проверяет `Pagination`. Ошибки валидации тела и правил (чужой UUID колонки, неверное значение, недопустимое действие) приходят как 400 со строковым `detail` из существующего обработчика, текст при необходимости уточняется для самокоррекции.
5. **Одна строка.** `GET .../rows/{row}`: метод репозитория строк по UUID в рабочем пространстве и метод `CosmeticTableService`, использующий общую подготовку колонок и формул с `table()` (без дублирования). Чужая или несуществующая строка — `ClientError` (400). Для ответа используется та же схема строки для LLM.
6. **Новые типы backend** (необходимы, так как проекция отличается от `CosmeticTable`): колонка схемы, строка, результат запроса. Файл `core/schemas/api/integration_cosmetic.py`, реэкспорт в `__init__.py`.
7. **mcp-service.** Новый репозиторий `repositories/cosmetic_repository.py` с протоколом `CosmeticRepositoryProtocol`. Транспорт и маппинг ошибок (400 → `ClientError` с `detail`, 401 → `UnauthorizedError`) выносится из `BackendRepository` в общий вспомогательный класс, без дублирования. `CosmeticReadService` (`core/services/cosmetic_read_service.py`) строит `TableQuery`, вызывает репозиторий и добавляет `next_offset`. Инструменты регистрирует `api/tables.py`, ресурс `panlab://schema` — там же.
8. **Входы инструментов.** `limit` и `offset` — обычные `int` без Pydantic-границ, чтобы значения `0`, `101`, `-1` доходили до backend и ошибка имела текст backend. Фильтр и сортировка — Pydantic-модели mcp-service (`core/schemas/api`, русские docstring, `Field(description=...)`), совпадающие по форме с backend `FilterSpec` и `SortRule`, `inputSchema` видна клиенту. Enum действий и направлений повторяют значения backend (`equals, contains, regex, gt, gte, lt, lte, is, in, not_in`). Названия из задачи (`eq`, `one_of`, `not_one_of`, действие для boolean) соответствуют `equals`, `in`, `not_in`, `is`. В описании инструмента используются реальные значения backend: таблица «тип колонки → действия» и два примера.
9. **Ответы.** Проекции mcp-service: `TableSchema`, `CosmeticRow`, `CosmeticPage {total, rows, next_offset}` (`next_offset` null, если `offset + len(rows) >= total`). Пустые значения null.

## Risks / Trade-offs

- Фильтр по формулам считает все строки в памяти (как `/api/cosmetics/query`) → допустимо для объёмов личной таблицы.
- Расхождение enum mcp-service и backend → тест сверки значений с OpenAPI backend и smoke-сравнение с `POST /api/cosmetics/query`.
- Имена в задаче (`eq`, `one_of`) отличаются от backend-enum → в описании инструмента используются значения backend.

