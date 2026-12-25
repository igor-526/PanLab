## ADDED Requirements

### Requirement: Агрегаты и итоги в инструментах MCP
`validate_formula`, `create_formula_column` и `update_formula` SHALL принимать агрегаты и возвращать `aggregates`. `search_cosmetics` SHALL принимать `totals` и возвращать их рядом со страницей, без активного фильтра — понятная ошибка. Руководство `formulas` MUST описывать функции, область, пустоты и лимит 5000 строк с проверяемыми примерами.

#### Scenario: Проверка и создание
- **WHEN** агент вызывает `validate_formula` с `col("Цена") / sum(col("Цена"))`, затем `create_formula_column`
- **THEN** ответ содержит `aggregates` с суммой, колонка создаётся, значения совпадают с `GET /api/cosmetics`

#### Scenario: Итоги по фильтру
- **WHEN** агент вызывает `search_cosmetics` с фильтром, `limit=2` и `totals=[{цена, sum}]`
- **THEN** `totals` содержит сумму всех подходящих строк, а не страницы
- **AND** без фильтра ответ — ошибка с пояснением

#### Scenario: Руководство
- **WHEN** клиент вызывает `get_guide("formulas")`
- **THEN** текст содержит раздел «Агрегаты» и совпадает с `formulas.md`
