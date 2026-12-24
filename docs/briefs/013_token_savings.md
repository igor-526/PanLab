# Бриф: 013_token_savings

Выполнено по прямому поручению пользователя без OpenSpec change. Задача только
документационная, профиль QG-DOCS. Архивация, коммит, тег и релиз не выполнялись.

## Router
### Проход 1
- Исполнитель назначен напрямую, DAG не запускался. Замеры токенов не проводились.

## Backend
### Проход 1
**Итог**
- Ядро pipeline разделено, созданы skills `backend` и `quality-gate` с профильными файлами.
- Роли сокращены до ссылок и таблиц «Что читать». `docs/instructions/backend.md` разбит на 4 файла и оглавление.
- Введены `## Handoff`, «Итог»/«Журнал», профили QG, `scripts/check_summary.sh`.
- Ядро pipeline получилось 8,4 КБ при ориентире 3–4 КБ, потому что в него вошла таблица ролей и handoff.
- Скрипты для smoke не добавлялись: smoke по правилам проекта выполняется командами в консоли, `mcp-smoke` уже использует `scripts/mcp_call.py`.
- Проверка скрипта: `scripts/check_summary.sh mcp lint,basedpyright` → 0 → успешно. Полный backend-прогон не запускался.
- Проверка ссылок `*.md` скриптом → 0 битых.

**Размеры, байт (было → стало)**
| Файл | Было | Стало |
|---|---|---|
| project-pipeline/SKILL.md | 21566 | 8435 |
| agents/backend.md | 11451 | 1673 |
| agents/quality_gate.md | 10389 | 709 |
| agents/planner.md | 3735 | 1553 |
| agents/router.md | 1439 | 1145 |
| agents/mcp.md | 2460 | 3161 |
| docs/instructions/backend.md | 34387 | 2545 (+4 тематических файла 32,7 КБ, читаются по разделу) |

Обязательное чтение: backend было ≈33 КБ (pipeline+роль), стало ≈10 КБ (ядро+роль+skill backend); gate было ≈32 КБ, стало ≈12 КБ для QG-FULL и меньше для остальных профилей; router ≈23 КБ → ≈9,6 КБ.

**Соответствие «старое место → новое место»**
| Требование | Где теперь |
|---|---|
| Общий контракт, spec-driven, root null, baseline, Makefile read-only, параллельность | project-pipeline (ядро) |
| DAG и возвраты | project-pipeline, раздел DAG |
| Раздел «Роль MCP» (write scope, проверки, make mcp) | agents/mcp.md, таблица ролей в ядре |
| Правила слоёв, импорты, именование, DI, одна сессия, compose без environment, POST/DELETE, UUID, async CM | skill backend/SKILL.md |
| Контракт ошибок 200/204/401/400, detail, DEBUG | backend/http-contract.md |
| Описания Pydantic | backend/pydantic.md |
| make format/lint/test, coverage, basedpyright, make be, smoke | backend/checks.md |
| Чеклист gate п. 1–12 | quality-gate/checklist-backend.md (пункты сохранены, нормы по ссылке) |
| Чеклист MCP | quality-gate/checklist-mcp.md |
| Роли router/planner/gate | agents/*.md и quality-gate/SKILL.md |
| Структура слоёв mcp-service | ссылка на skill backend из agents/mcp.md |
| Запреты release/archive | project-pipeline, раздел «Завершение» |
| Правило make be в AGENTS.md, smoke, agents.md, backend.md | ссылки на профили и backend/checks.md |

**Решения без явного указания**
- Для QG-LITE `make be` и smoke требуются при изменении кода, зависимостей, Dockerfile, compose или миграций.
- Разделение backend.md по темам и имена файлов выбраны мной. README и smoke.md обновлены под новые якоря.
- Добавлены тонкие адаптеры Claude для skills backend и quality-gate.
