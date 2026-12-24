## Context

Обычные маршруты `/api/cosmetics` адресуют ячейки ключами колонок, а формулы требуют `context` (отпечаток источников) и `revision`. LLM не должен знать эти детали, поэтому интеграционное API принимает только UUID и само подставляет контекст и ревизию из текущей таблицы. Существующие сервисы (`CosmeticService`, `CosmeticCellService`, `CosmeticColumnService`, `CosmeticTableService.formula_preview`) переиспользуются, правила валидации не дублируются.

## Goals / Non-Goals

**Goals:** запись по UUID, возврат `{uuid}` при создании, валидация формул без побочных эффектов, руководство по формулам из единственного источника.
**Non-Goals:** пакетные операции, серверное подтверждение удаления, UI, миграции.

## Decisions

1. **Права и блокировка.** Все изменяющие маршруты используют зависимость `integration_user_for_update` (блокировка строки пользователя, как `current_user_for_update`). Для этого `IntegrationTokenService.authenticate` получает параметр `lock`. Валидация формул не пишет и идёт без блокировки.
2. **Строки и ячейки.** `CosmeticService.create` возвращает UUID, обычный маршрут его игнорирует. `CosmeticCellService.write(workspace, row, column, value)` повторяет проверки `save` (колонка есть, не формульная, редактируемая, значение подходит типу, строка своя), но без ключа колонки. `save` и `write` используют общую проверку колонки. Тело `{"value": ...}` (`CellValue`), справочник — список UUID вариантов.
3. **Колонки.** `IntegrationColumnService` (`core/services/integration_column_service.py`) строит `ColumnSettings` для `CosmeticColumnService`. Вход интеграции — компактные схемы вместо полного `ColumnSettings` (стили и ширины агенту не нужны): создание `{title, type, editable, multiple, options, fill, hint}`, изменение частичное по `model_fields_set` (`title, editable, multiple, fill, hint`). Недостающие настройки (оформление, варианты, формулу и ревизию) сервис берёт из текущей колонки. Тип не меняется, правила `CosmeticColumnService.change` остаются в силе (в том числе очистка ячеек удалённых вариантов). `CosmeticColumnService.create` возвращает UUID.
4. **Справочник.** `POST .../columns/{column}/options` принимает полный список `[{uuid|null, label}]`, вызывает `change` с прежними настройками и возвращает актуальные варианты с UUID (новые получают UUID).
5. **Формулы.** `IntegrationFormulaService` (`core/services/integration_formula_service.py`): источники и `context` вычисляются из текущих колонок (`formula_sources`, `formula_context`), ревизия для существующей колонки берётся из хранилища при проверке и из тела при изменении. `validate` оборачивает `CosmeticTableService.formula_preview`: ошибка компиляции даёт `valid=false` и текст в `errors`, иначе `valid=true`, `preview` до 5 строк, а ошибки вычисления в строках (деление на ноль) также попадают в `errors` текстом «Имя: причина» (`valid` означает «формулу можно сохранить»). Создание формульной колонки и изменение выражения вызывают `CosmeticColumnService.create/change` с тем же контекстом. Оформление при создании необязательно (`appearance`: `fill`, `hint`).
6. **Новые типы backend** (`core/schemas/api/integration_write.py`, реэкспорт): `IntegrationCreated`, `IntegrationCellInput`, `IntegrationColumnCreate`, `IntegrationColumnUpdate`, `IntegrationOptions`, `IntegrationOptionList`, `IntegrationFormulaCheck`, `IntegrationFormulaValidation`, `IntegrationFormulaColumn`, `IntegrationFormulaUpdate`. Нужны, так как проекция для LLM отличается от форм UI.
7. **mcp-service.** Три ресурса — три модуля `api` (`rows.py`, `columns.py`, `formulas.py`), каждому соответствуют сервис, протокол и репозиторий (`RowRepository`, `ColumnRepository`, `FormulaRepository`) на общем `IntegrationClient`, который принимает 200 и 204. Ошибки 400 пересылаются как ошибки инструмента с текстом `detail`. Успешные ответы краткие: `{uuid}`, `{ok: true}`, список вариантов.
8. **Деструктивность.** `delete_cosmetic`, `delete_column` — `destructiveHint=true`, остальные записывающие — `false`. В описании: вызывать только по явной просьбе, при неявной сначала спросить в чате.
9. **Руководство.** `docs/instructions/formulas.md` попадает в образ через `additional_contexts` compose и `COPY --from` в Dockerfile (`/app/docs/formulas.md`), путь задаёт `FORMULAS_GUIDE_PATH`. `get_formula_guide` и ресурс `panlab://formulas/guide` читают файл через `FormulaGuideProtocol`, текст не дублируется. В `formulas.md` добавляется короткий раздел про проверку через MCP.
10. **update_formula.** Инструмент читает схему, берёт ревизию колонки и отправляет её в backend (проверка ревизии сохраняется). Не формульная колонка даёт ошибку.
11. **create_formula_column.** Сначала `validate`, при `valid=false` возвращает `{created: false, errors}` без вызова создания, иначе создаёт и возвращает `uuid` и превью.

## Risks / Trade-offs

- Изменение формулы или оформления формульной колонки повышает её ревизию (так работает `change`) → допустимо.
- Ошибка вычисления в строках превью делает `valid=false`, и инструмент `create_formula_column` не создаёт колонку, пока агент не обработает такой случай в формуле (например, `ifelse`). Сам backend-маршрут создания проверяет только компиляцию, как обычный UI.
- `additional_contexts` требует Compose v2.17+ → проверяется `make mcp`.
