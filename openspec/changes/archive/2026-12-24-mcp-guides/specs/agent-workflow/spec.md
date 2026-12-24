## ADDED Requirements

### Requirement: Smoke руководств MCP
Скилл `mcp-smoke` SHALL содержать сценарий проверки основной инструкции, `get_guide` (оглавление, тема, неизвестная тема), ресурсов руководств и алиаса `get_formula_guide`.

#### Scenario: Прохождение сценария
- **WHEN** выполнен сценарий руководств на пересобранном контейнере
- **THEN** `initialize` содержит правило про UUID, `get_guide("formulas")` совпадает с `formulas.md`, неизвестная тема даёт код 1 со списком тем
