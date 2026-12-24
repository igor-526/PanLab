# Вход для агентов

Перед работой прочитайте `.agents/skills/project-pipeline/SKILL.md` — ядро
проектного контракта, затем назначенную роль `agents/<роль>.md` и `## Handoff`
в brief. Без явно назначенной роли вход — `agents/router.md`. Профильные правила
роль читает по таблице «Что читать» в своём файле, а не целиком.

По операции загрузите `.agents/skills/versioning/SKILL.md`,
`.agents/skills/completion/SKILL.md` или `.agents/skills/smoke/SKILL.md`.
Существующие `openspec-*` skills используйте из того же общего каталога;
не копируйте и не переписывайте generated skills. Все артефакты OpenSpec
создавайте на **русском языке** (см. `openspec/config.yaml`).

Discovery, ограничения CLI и источники: `docs/instructions/agents.md`.
Переход planning → исполнитель автономный; PASS не разрешает завершение/релиз.

Объём проверок задаёт профиль gate (QG-DOCS, QG-LITE, QG-FULL) из handoff, см.
`.agents/skills/quality-gate/profiles.md`. Пересборка `make be`, smoke и
`make mcp` обязательны по правилам профиля: [backend checks](.agents/skills/backend/checks.md),
[smoke](docs/instructions/smoke.md), [mcp](agents/mcp.md). Контейнер после
пересборки остаётся запущенным, `/health` проверяется перед передачей.
Для задач без изменения контейнеров (документация, инструкции, skills) они не нужны.
