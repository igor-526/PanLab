# Вход для агентов

Перед работой прочитайте `.agents/skills/project-pipeline/SKILL.md` — единый
проектный контракт, затем назначенную роль `agents/<роль>.md` и входные файлы
handoff. Без явно назначенной роли вход — `agents/router.md`.

По операции загрузите `.agents/skills/versioning/SKILL.md`,
`.agents/skills/completion/SKILL.md` или `.agents/skills/smoke/SKILL.md`.
Существующие `openspec-*` skills используйте из того же общего каталога;
не копируйте и не переписывайте generated skills. Все артефакты OpenSpec
создавайте на **русском языке** (см. `openspec/config.yaml`).

Discovery, ограничения CLI и источники: `docs/instructions/agents.md`.
Переход planning → backend автономный; PASS не разрешает завершение/релиз.

После работы всегда пересобирайте и запускайте backend командой `make be`.
Выполняйте [smoke](docs/instructions/smoke.md) только на обновлённом контейнере.
После исправлений повторяйте сборку и smoke. Оставляйте контейнер запущенным
и проверьте доступность `/health` перед передачей результата.

Для работ с `services/mcp-service` или `/api/integrations` назначается роль
`agents/mcp.md` (скилл `.agents/skills/mcp-smoke/SKILL.md`). После изменений MCP
или интеграционного API пересоберите `make mcp` и пройдите smoke MCP.

Для работ UI читайте `.agents/skills/frontend/SKILL.md` и
`docs/instructions/frontend.md`; исполнение остаётся в DAG через backend-роль
с явным write scope (отдельная обязательная роль в цепочке не нужна).
