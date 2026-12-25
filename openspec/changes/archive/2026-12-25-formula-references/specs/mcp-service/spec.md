## MODIFIED Requirements

### Requirement: Инструменты формул, руководство и промпты
Сервис SHALL предоставлять `get_formula_guide` (устаревший алиас `get_guide("formulas")`, в описании помечен «Deprecated»), `validate_formula` (`readOnlyHint=true`), `create_formula_column`, `update_formula`, ресурс `panlab://formulas/guide` и промпты `fill_table`, `create_formula_column_with_helpers`, `cleanup_columns`. Инструменты формул принимают ссылки на формульные колонки и возвращают `dependencies` и `warnings`. Руководство MUST читаться из `docs/instructions/formulas.md`.

#### Scenario: Руководство
- **WHEN** клиент вызывает `get_formula_guide`, `get_guide("formulas")` или читает ресурс
- **THEN** ответ совпадает с содержимым `formulas.md`, в нём описаны ссылки на формулы, цикл, лимиты и пакетные цепочки

#### Scenario: Проверка без побочных эффектов
- **WHEN** вызывается `validate_formula`
- **THEN** результат содержит `valid`, ошибки на русском, превью до 5 строк, `dependencies` и `warnings`, таблица до и после совпадает

#### Scenario: Создание формульной колонки
- **WHEN** вызывается `create_formula_column` с невалидной формулой или циклом
- **THEN** колонка не создаётся, ответ содержит ошибки
- **AND** с валидной формулой возвращается `uuid` и превью

#### Scenario: Сложная логика
- **WHEN** агент создаёт формулу, затем вторую, читающую первую, и меняет исходное значение
- **THEN** значения обеих колонок совпадают с ожидаемыми и пересчитываются

#### Scenario: Списки
- **WHEN** клиент вызывает `prompts/list` и `resources/list`
- **THEN** есть три промпта (каждый ссылается на инструменты по именам), схема, руководство формул, оглавление руководств и шаблон `panlab://guides/{topic}`

#### Scenario: Авторизация
- **WHEN** токен отсутствует или неверен
- **THEN** изменения невозможны, а другой пользователь не видит изменений

## ADDED Requirements

### Requirement: Схема таблицы с формульными источниками
`get_table_schema` SHALL помечать формульные колонки признаком `formula` и типом результата и перечислять их среди допустимых источников формул вместе с зависимостями.

#### Scenario: Схема
- **WHEN** агент вызывает `get_table_schema` при наличии формул
- **THEN** формульные колонки содержат `formula=true`, `result_type` и список источников
