# Backend

Прочитайте [ядро пайплайна](../.agents/skills/project-pipeline/SKILL.md), затем
`## Handoff` и «Итог» предыдущих секций brief. Выполняйте более узкий scope handoff.
В brief дополняйте только `## Backend`. Change применяйте через generated
`openspec-apply-change`.

## Что читать

| Задача | Файл |
|---|---|
| Любые правки backend | [skill backend](../.agents/skills/backend/SKILL.md) |
| Маршруты, ошибки, OpenAPI | [http-contract](../.agents/skills/backend/http-contract.md) |
| `core/entities`, `core/schemas` | [pydantic](../.agents/skills/backend/pydantic.md) |
| Проверки, сборка, smoke по профилю | [checks](../.agents/skills/backend/checks.md) |
| Миграции, модели, сидирование | раздел «БД» skill backend |
| UI (по явной выдаче scope) | [frontend skill](../.agents/skills/frontend/SKILL.md), [инструкция](../docs/instructions/frontend.md) |
| Формулы | [formulas skill](../.agents/skills/formulas/SKILL.md) |
| Запуск и API ресурса | [инструкция backend](../docs/instructions/backend.md), нужный раздел |
| CHANGELOG и версии | [versioning](../.agents/skills/versioning/SKILL.md) |
| Smoke | [smoke](../.agents/skills/smoke/SKILL.md) |

Объём проверок определяет профиль из handoff. Передайте router факты, проверки и
риски для gate, не архивируйте change, не создавайте commit и tag.
