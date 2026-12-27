# agent-workflow Specification

## Purpose

Определяет роли разработки PanLab и порядок передачи задач и результатов проверок.

## Requirements

### Requirement: Роль mcp
`agents/mcp.md` SHALL описывать роль, владеющую `services/mcp-service`, `docs/instructions/mcp.md`, `.docker-compose/docker-compose.mcp.yml` и скиллом `mcp-smoke`, и обязательные проверки: `make format`, `make lint`, `make test`, `basedpyright`, `make mcp`, smoke и `/health`. Роль MUST быть описана в `AGENTS.md`, `project-pipeline`, `docs/instructions/agents.md`, router, planner и quality_gate (чеклист MCP).

#### Scenario: Правило пересборки
- **WHEN** меняется MCP или `/api/integrations`
- **THEN** выполняется `make mcp` и smoke по `mcp-smoke`, контейнеры остаются запущенными

### Requirement: Скилл mcp-smoke
Скилл SHALL содержать пошаговую проверку с динамическим определением адресов, локальный `mcp.json` с токеном и `scripts/mcp_call.py` на официальном MCP-клиенте. Исключение из правила «smoke без скриптов» MUST быть зафиксировано в скилле и `docs/instructions/smoke.md`.

#### Scenario: Smoke
- **WHEN** выполняется скилл на пересобранных `make be` и `make mcp`
- **THEN** через `/t/<token>/mcp` и Bearer получен список инструментов и вызван `whoami`, неверный токен даёт ошибку, перевыпуск отключает старую ссылку

### Requirement: Сценарии чтения в mcp-smoke
Скилл `mcp-smoke` SHALL содержать сценарии чтения таблицы косметики через `scripts/mcp_call.py`: схема, страница, поиск с фильтром и сортировкой, справочник, ошибки и сравнение с `POST /api/cosmetics/query`.

#### Scenario: Smoke чтения
- **WHEN** выполняется скилл на пересобранных `make be` и `make mcp` с не менее чем 60 тестовыми средствами
- **THEN** ответы на вопросы «сколько всего средств», «найди средства по условию на две колонки с сортировкой» и «что в справочнике колонки X» совпадают с данными backend

### Requirement: Сценарии записи и формул в mcp-smoke
Скилл `mcp-smoke` SHALL содержать сценарии записи таблицы и формул через `scripts/mcp_call.py`: создание строк и колонок, ячейки восьми типов, ошибки, удаление, варианты справочника, порядок и закрепление, руководство, проверка и создание формул, два примера из `formulas.md`, сверка с `GET /api/cosmetics`.

#### Scenario: Smoke записи
- **WHEN** выполняется скилл на пересобранных `make be` и `make mcp`
- **THEN** все критерии 1–11 задачи 011_3 подтверждены командами и кодами, токен не попадает в логи

### Requirement: Smoke раздела интеграций
Инструкция smoke SHALL содержать сценарий выпуска, перевыпуска и отзыва токена в UI с проверкой `scripts/mcp_call.py` старым и новым токеном и подключением клиента по скопированной ссылке.

#### Scenario: Проверка токена после перевыпуска
- **WHEN** токен перевыпущен в UI
- **THEN** старая ссылка отвечает 401, новая вызывает `whoami` и `search_cosmetics`

### Requirement: Smoke руководств MCP
Скилл `mcp-smoke` SHALL содержать сценарий проверки основной инструкции, `get_guide` (оглавление, тема, неизвестная тема), ресурсов руководств и алиаса `get_formula_guide`.

#### Scenario: Прохождение сценария
- **WHEN** выполнен сценарий руководств на пересобранном контейнере
- **THEN** `initialize` содержит правило про UUID, `get_guide("formulas")` совпадает с `formulas.md`, неизвестная тема даёт код 1 со списком тем
