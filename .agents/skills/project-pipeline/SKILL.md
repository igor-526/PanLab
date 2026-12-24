---
name: project-pipeline
description: Ядро агентного пайплайна PanLab - роли router, planner, backend, mcp и quality_gate, DAG, handoff, brief и запреты. Использовать при разработке и проверке изменений проекта.
---

# Агентный пайплайн PanLab

Это общий контракт. Профильные правила лежат рядом с ролями и читаются по
таблице в файле роли, не целиком. Каждое правило записано в одном месте.

## Общий контракт

Работайте по-русски, без выдуманных результатов. Артефакты OpenSpec — на
русском (структурные заголовки и `SHALL`/`MUST` — на английском). Читайте
handoff, «Итог» предыдущих секций brief и только перечисленные в `read_scope`
файлы. Весь brief, полный diff и все артефакты OpenSpec читайте лишь при
необходимости, указанной в handoff. Требования меняет planner, не исполнитель.

PanLab ведётся **spec-driven**. До реализации planner готовит change OpenSpec и
записывает в brief его идентификатор и результат `openspec validate <change> --strict`.
Одной постановки в `docs/tasks` недостаточно. Если `openspec list --json` вернул
`root: null`, сообщите пользователю и согласуйте инициализацию или хранилище,
реализацию не начинайте. Исключение — прямое поручение пользователя реализовать
без OpenSpec, его фиксируют в brief. Отсрочка OpenSpec на время обсуждения
действует только до начала реализации.

Сохраните исходный dirty diff, untracked файлы и чужие правки: не откатывайте
и не присваивайте их. Зафиксируйте HEAD, status и sha256 защищённых файлов, но
не содержимое `.env`. Оба Makefile read-only без прямой просьбы их изменить.
Параллелить можно только непересекающиеся write scope, включая секции brief.
Общие тесты и форматирование не запускают одновременно с правками другого агента.

README хранит обзор и ссылки, эксплуатация лежит в `docs/instructions`. Вложенные
README для инструкций и маркировки слоёв не создают. В коде оставляйте пояснения
причин и ограничений, директивы и обязательные docstring, убирайте пересказ кода.

## Роли

| Роль | Файл | Write scope | Профильные правила |
|---|---|---|---|
| router | [router](../../../agents/router.md) | своя секция brief | нет |
| planner | [planner](../../../agents/planner.md) | `openspec/**`, `## Planner` | [профили gate](../quality-gate/profiles.md), generated `openspec-propose` или `openspec-update-change` |
| backend | [backend](../../../agents/backend.md) | `services/backend/**`, README, инструкции, проектные skills, `## Backend`; `services/frontend/**` только по явной выдаче | [skill backend](../backend/SKILL.md), [frontend](../frontend/SKILL.md) для UI |
| mcp | [mcp](../../../agents/mcp.md) | `services/mcp-service`, `docs/instructions/mcp.md`, compose MCP, `mcp-smoke`, `## MCP` | [mcp-smoke](../mcp-smoke/SKILL.md); API `/api/integrations` и токен остаются у backend |
| quality_gate | [quality_gate](../../../agents/quality_gate.md) | только `## Quality_gate` | [skill quality-gate](../quality-gate/SKILL.md) |

Backend и mcp применяют change через generated `openspec-apply-change`. Остальные
generated `openspec-*` skills загружают только по прямой команде. Их не переписывают
и не копируют. Router создаёт секцию brief для нового владельца заранее. Явно
назначенный исполнитель работает в своей роли и не запускает DAG заново.

## DAG и возвраты

`router → planner → backend и/или mcp → quality_gate → PASS`

1. Router передаёт planner задачу, baseline, change, scope и запреты.
2. Planner согласует реальные вопросы, готовит валидный change, назначает
   профиль gate и пишет в brief `## Handoff`.
3. После валидного change или прямого исключения пользователя router без
   повторного согласования запускает исполнителя.
4. Исполнитель реализует согласованное, обновляет README, инструкции и
   CHANGELOG, выполняет проверки по [skill backend](../backend/checks.md) или
   [agents/mcp.md](../../../agents/mcp.md) и передаёт gate доказательства.
5. Gate независимо проверяет результат. Дефекты возвращает блоком замечаний
   (файл, ожидалось, наблюдалось, владелец). Router возвращает их исполнителю,
   а при проблеме в требованиях — planner, затем исполнителю и снова gate.
6. Повторять до PASS. Собственное исправление без повторного gate не принимают.
   Остановить проход до PASS можно по просьбе пользователя либо из-за реального
   блокера с доказательством. Не подменяйте субагентов собственной работой и не
   изображайте независимый gate.

## Handoff

Planner (и router при возврате) пишет в brief секцию `## Handoff` до 40 строк.
Поля: `role`, `task`, `change`, `tasks`, `profile` (QG-DOCS, QG-LITE или
QG-FULL), `write_scope`, `read_scope` (файлы и разделы), `skip` (что читать
не нужно), `acceptance`, `verify`, `baseline`. Получатель опирается на него и
не изучает проект заново. Новые требования возвращают planner.

## Brief

`docs/briefs/<имя задачи>.md`, структура — [EXAMPLE](../../../docs/briefs/EXAMPLE.md).
Каждая роль узким patch дополняет только свою секцию с датой и номером прохода и
не стирает чужие записи. Секция делится на «Итог» (до 15 строк, читается
следующей ролью) и «Журнал». Команды записывают как «команда → exit code → одна
строка результата», длинный вывод кладут в `docs/briefs/logs/<имя>.log`.
Собственную проверку отделяйте от сообщения коллеги.

## Завершение и версии

Текущие изменения идут в `docs/CHANGELOG.md` под «Не выпущено» через
[versioning](../versioning/SKILL.md). Архивация, финальная sync main specs,
выпуск, коммит, тег, новая ветка и закрытие не следуют из задачи «реализовать»
или PASS. Их активирует только отдельная прямая команда пользователя через
[completion](../completion/SKILL.md). Не следуйте lifecycle подсказке CLI,
если она нарушает запрет.
