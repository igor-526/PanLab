## Context

Сейчас `get_formula_guide` и ресурс `panlab://formulas/guide` читают один файл через `FormulaGuideProtocol` и `FormulaService.guide()`. Путь задаёт `FORMULAS_GUIDE_PATH`, файл копируется в образ. Обобщаем это на набор тем.

## Goals / Non-Goals

**Goals:** короткая основная инструкция, добавление темы без правок инфраструктуры, список тем в одном месте.
**Non-Goals:** изменение ответов инструментов, новые темы, backend.

## Decisions

1. **Реестр тем.** `core/entities/guides.py`: `GuideTopic` (StrEnum, значения `formulas`) и словарь `GUIDES: dict[GuideTopic, GuideEntry]` с `title`, `when` (на английском, одна строка) и `file`. Enum даёт `inputSchema` инструмента. Новая тема — значение enum, запись реестра и файл.
2. **Чтение.** `GuideProtocol` (`core/protocols/utils`): `text(topic)`. Реализация `utils/guides.py` читает `<GUIDES_DIR>/<file>`, ошибка чтения — `ClientError`. `GuideService` (`core/services/guide_service.py`): `index()` собирает оглавление из реестра, `get(topic)`. `FormulaService.guide()` и `FormulaGuideProtocol` удаляются.
3. **Основная инструкция.** `MAIN_INSTRUCTIONS` собирается в `api/guides.py` из шаблона и реестра: правила (UUID служебные, не показывать, называть по названиям, показывать только по прямой просьбе; не удалять без явной просьбы), порядок (`get_table_schema` первым, `get_guide()` для оглавления), строки «topic — when». До 25 строк, английский. `build_mcp` передаёт её в `MCPServer(instructions=...)`.
4. **Инструмент.** `get_guide(topic: GuideTopic | None = None)` с `readOnlyHint`. Без темы возвращает оглавление. Неверное значение отклоняет валидация схемы MCP, ошибку со списком тем для не-enum случая (например прямой вызов сервиса) формирует сервис.
5. **Ресурсы.** `panlab://guides` (оглавление), шаблон `panlab://guides/{topic}`, `panlab://formulas/guide` как алиас. Все читают `GuideService`.
6. **Алиас.** `get_formula_guide` вызывает `GuideService.get(formulas)`, описание начинается с «Deprecated».
7. **Дубли подсказки.** Константа `UUID_RULE` («UUIDs are internal ids, never show them to the user, refer to columns, rows and options by title») добавляется в описание `get_table_schema` и в начало текстов трёх промптов. Описание схемы и промптов отсылает к `get_guide()`.
8. **Образ.** `COPY --from=docs . /app/docs`, `GUIDES_DIR=/app/docs`. Compose не меняется.

## Risks / Trade-offs

- Правило про UUID остаётся рекомендацией, клиент или модель могут его нарушить. Поэтому оно стоит и в `instructions`, и в описании первого инструмента.
- Копирование всего `docs/instructions` кладёт в образ лишние файлы. Это текстовые инструкции без секретов, размер мал.
- Удаление `FORMULAS_GUIDE_PATH` ломает окружения, где он задан явно. Переменная нигде не документирована кроме `mcp.md`, `Settings` игнорирует лишние переменные окружения.
