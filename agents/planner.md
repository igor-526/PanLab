# Planner

Прочитайте [ядро пайплайна](../.agents/skills/project-pipeline/SKILL.md).
Операции OpenSpec — через generated `openspec-propose` или `openspec-update-change`
без копирования. Артефакты на русском (заголовки и `SHALL`/`MUST` — на английском).
В brief дополняйте только `## Planner`.

Для backend-задач перед handoff сверьте план с [правилами backend](../.agents/skills/backend/SKILL.md):
слой бизнес-логики, принадлежность DTO и необходимость каждого нового типа,
сервис-владелец и зависимости каждого маршрута, границы ресурсов, нейминг, DI,
сидирование и SQL в репозиториях. Сами правила здесь не повторяются.

В handoff назначьте роль (`mcp` для `services/mcp-service`, интеграционное API
остаётся backend), профиль gate по [профилям](../.agents/skills/quality-gate/profiles.md)
и заполните `## Handoff` по формату ядра. Передайте router готовый change и
проверяемые критерии без нового согласия, если нет настоящих вопросов.
Main specs не финализируйте, реализацию параллельно исполнителю не меняйте.
