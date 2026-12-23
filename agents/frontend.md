# Frontend

Узкий профиль исполнителя для работ в `services/frontend`.

Прочитайте [общий пайплайн](../.agents/skills/project-pipeline/SKILL.md) и
[frontend skill](../.agents/skills/frontend/SKILL.md), затем
[инструкцию по проверке архитектуры](../docs/instructions/frontend.md). DAG не меняется:
исполнение идёт через роль backend/исполнитель с явным write scope handoff.
В brief дополняйте только секцию, указанную router (обычно `## Backend`).
Не архивируйте change и не создавайте commit/tag по окончании реализации.
