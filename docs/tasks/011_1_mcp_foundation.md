# MCP: основа — токен интеграции, интеграционное API и каркас mcp-service
## Контекст
Основное управление продуктом будет через MCP. Планирование и принятые решения описаны в [011_0_mcp_planning.md](011_0_mcp_planning.md). Эта задача — первый из четырёх этапов. После неё MCP-клиент может подключиться по токену, а инструмент `whoami` возвращает пользователя. Бизнес-инструментов таблицы ещё нет.

## Принятые решения
- Авторизация MCP — только персональный токен интеграции. Он бессрочный, даёт и чтение, и запись. У пользователя максимум один токен. Перевыпуск мгновенно делает старый токен недействительным.
- Один пользователь — один workspace. Токен привязан к пользователю, параметра workspace в инструментах нет.
- Допускается токен в URL: `https://mcp.panlab.devil-on-the-wheel.ru/t/<token>/mcp`. Также принимается `Authorization: Bearer <token>` на `/mcp`.
- MCP-сервис не имеет БД и не хранит токен. Он на каждый запрос берёт токен из URL или заголовка и пробрасывает его в backend. Сессий нет (stateless HTTP).
- MCP обращается только к префиксу `/api/integrations` backend. Cookie-авторизация этого префикса не принимает.
- Описания инструментов и промптов на английском. UI и документация на русском.
- Деплой, OAuth, аудит, пакетные операции вне объёма. Деплой идёт отдельными задачами, поддомен — `mcp.panlab.devil-on-the-wheel.ru`.

## Что нужно сделать

### 1. Агентные правила
- Создать `agents/mcp.md`. Роль владеет `services/mcp-service`, `docs/instructions/mcp.md`, `.docker-compose/docker-compose.mcp.yml` и скиллом `mcp-smoke`. Изменения backend (интеграционное API, токен) остаются у роли backend. Описать обязательные проверки роли: `make format`, `make lint`, `make test`, `basedpyright`, затем `make mcp`, smoke через скилл и `/health`.
- Обновить `AGENTS.md`, `.agents/skills/project-pipeline/SKILL.md` и `docs/instructions/agents.md`. Описать роль в DAG, write scope, правило «после изменений MCP или интеграционного API пересобрать `make mcp` и пройти smoke». Для изменений backend, затрагивающих `/api/integrations`, добавить такой же smoke MCP.
- Обновить `agents/router.md`, `agents/quality_gate.md` и `agents/planner.md` там, где перечислены роли. Quality gate получает чеклист MCP: структура каталогов, контейнер, `/health`, вызов инструментов, отсутствие секретов в логах.
- Правка обоих Makefile в корне и в сервисах разрешена этой задачей прямо (добавление целей MCP).

### 2. Backend: токен интеграции
- Таблица `integration_tokens` и миграция Alembic: `uuid`, `user_uuid` (уникальный, внешний ключ), `token_hash` (уникальный, SHA-256 hex), `created_at`, `rotated_at` (UTC, nullable). Строки — `String(length)`, без доменных `CheckConstraint`.
- Формат токена `pl_` + 32 случайных байта в urlsafe-base64. Хэш без соли. Токен показывается только в ответе на выпуск.
- Entity, протокол репозитория, репозиторий, сервис `IntegrationTokenService`, схемы API — по правилам [backend](../../agents/backend.md). Один сервис на ресурс, зависимости собираются в `depends`.
- Эндпоинты под cookie-авторизацией, префикс `/api/auth`:
  - `GET /api/auth/integration-token` → `{exists, created_at, rotated_at}`, значения токена нет.
  - `POST /api/auth/integration-token` → `{token, created_at, rotated_at}`. Создаёт или перевыпускает за одну транзакцию с блокировкой (`current_user_for_update`), параллельные вызовы не ломают уникальность.
  - `DELETE /api/auth/integration-token` → 204, отзыв токена. (Нужен UI для отзыва, это не OAuth.)
- Каскад: при удалении пользователя токен удаляется (если удаление пользователей есть).
- Зависимость `integration_user` в `depends/auth.py`. Токен читается из заголовка `X-Integration-Token`, ищется по хэшу, возвращает `(User, workspace UUID)`. Без токена или с неизвестным токеном — 401 со строковым `detail`. Используется константное по времени сравнение там, где сравниваются секреты.
- Префикс `/api/integrations`, тег «Интеграции», новый модуль `api/integrations.py` или пакет. Эндпоинт `GET /api/integrations/me` возвращает `{uuid, email или логин, имя}` в том же составе, что `Profile`, без лишних полей. Тот же ответ, что отдаёт `/api/auth/me`, повторно использует `ProfileService`.
- Токен и заголовок не попадают в логи backend и в Sentry. Проверить настройки логирования и `before_send` Sentry, если они есть.

### 3. Каркас services/mcp-service
Структура зеркалит backend и называется точно так же:
```
services/mcp-service/
  Dockerfile  Makefile  pyproject.toml  uv.lock  .env.example  .python-version  .flake8
  scripts/start.sh
  src/
    settings.py  main.py  (по образцу backend)
    api/  core/{services,protocols/{repositories,utils},schemas/{api,projections},entities}/
    depends/{auth,repositories,services,utils}.py
    repositories/  utils/
  tests/
```
- Python 3.15.3, uv, официальный пакет `mcp` (FastMCP) с Streamable HTTP, `httpx` для клиента backend, `pydantic-settings`, `sentry-sdk`. Dev-зависимости, ruff, mypy, basedpyright, flake8, pytest, покрытие не ниже 90% — как в backend. Точные версии берутся актуальные на момент работы.
- Настройки только через `.env`: `BACKEND_URL` (в compose `http://backend-service:8000`), `ENVIRONMENT`, `DEBUG`, Sentry. Структура `.env.example` как у backend. В compose нет секции `environment:`, только `env_file`.
- Маршруты: `GET /health` → 200 `{"status":"ok"}`, `/mcp` (Bearer) и `/t/{token}/mcp` (токен в пути) обслуживают один и тот же MCP-сервер. Токен из пути переносится в контекст запроса, а не в логи. Путь в логах маскируется (`/t/***/mcp`).
- Слои как в backend: инструменты регистрируются в `api/`, логика в `core/services/*_service.py`, протоколы в `core/protocols/repositories/*_protocol.py`, httpx-клиент в `repositories/*_repository.py`, DI в `depends/`. Названия классов с суффиксами `Service` и `Protocol`. Все модели Pydantic с русскими docstring и `Field(default=..., description=...)` кроме описаний самих инструментов (английские).
- Репозиторий backend-клиента: единый `httpx.AsyncClient`, таймауты, заголовок `X-Integration-Token`, перевод ответов 401 и 400 в доменные ошибки. Ошибка 400 backend (поле `detail`) превращается в MCP-ошибку инструмента с тем же текстом, чтобы LLM могла поправить вызов. 401 превращается в ошибку «токен недействителен или перевыпущен». Прочие сбои логируются без токена.
- Инструмент `whoami` (английское описание, `readOnlyHint=true`): вызывает `GET /api/integrations/me`.

### 4. Docker и Makefile
- `.docker-compose/docker-compose.mcp.yml` по образцу frontend: сервис `mcp-service`, образ `panlab-mcp:latest`, порт `${MCP_PORT:-8811}:8000`, healthcheck на `/health`, внешняя сеть `panlab-backend_default`.
- В корневом `Makefile`: переменная `DC_MCP` и цели `mcp`, `mcp-stop`, `mcp-attach`, `mcp-build`, `mcp-build-nc` по аналогии с `fe`. Цели `format`, `lint`, `test` вызывают и `services/mcp-service`. Цель `full-check` остаётся рабочей.
- `services/mcp-service/Makefile` — те же цели, что у backend.
- `make mcp` зависит от запущенного backend, это зафиксировано в инструкции.

### 5. Скилл mcp-smoke
- `.agents/skills/mcp-smoke/SKILL.md`. Описывает пошаговую проверку: определить адреса контейнеров динамически, получить токен, вызвать инструменты, сверить результат.
- Токен хранится открыто в `.agents/skills/mcp-smoke/mcp.json` (обычный JSON-конфиг MCP-клиента с URL и токеном). Файл создаётся и обновляется командами из скилла после выпуска токена тестовым пользователем. Он разрешён к коммиту, так как токен локальный.
- В скилле есть консольный клиент `scripts/mcp_call.py` (официальный MCP-клиент) для вызова инструментов. Исключение из правила smoke «без скриптов» фиксируется в скилле явно.
- Дополнить `docs/instructions/smoke.md` разделом «MCP» и ссылкой на скилл. Тестовый пользователь создаётся регистрацией, как в существующем smoke, и отдельной учётной записи не требует.

### 6. Документация
- `docs/instructions/mcp.md`: запуск, переменные, структура, авторизация, требование к будущему деплою не логировать путь `/t/*` на reverse-proxy.
- README корня: сервис, порт, ссылки. `docs/CHANGELOG.md` под «Не выпущено». Версию не повышать.

## Критерии приёмки
1. `agents/mcp.md` существует, роль описана в `AGENTS.md`, `project-pipeline`, `docs/instructions/agents.md` и в файлах роутера и gate. Ссылки валидны.
2. Миграция применяется до head на PostgreSQL. `alembic current` совпадает с head.
3. Без сессии три эндпоинта `/api/auth/integration-token` возвращают 401. После входа `POST` возвращает токен с префиксом `pl_`, `GET` показывает `exists=true` и не содержит значения токена. Повторный `POST` меняет токен, старый после этого даёт 401 на `/api/integrations/me`, новый даёт 200. `DELETE` отзывает токен, затем `GET` показывает `exists=false`.
4. В БД нет открытого токена, только хэш. Токен не встречается в логах контейнеров backend и mcp-service.
5. `/api/integrations/me` с cookie, но без токена — 401. С токеном и без cookie — 200.
6. Все ответы ошибок backend имеют единственное строковое поле `detail`, коды только 200, 204, 400, 401. OpenAPI содержит новые операции.
7. `make mcp` собирает и запускает контейнер, он healthy, `GET /health` → 200 `{"status":"ok"}`.
8. `scripts/mcp_call.py` через `/t/<token>/mcp` и через заголовок Bearer получает список инструментов и успешно вызывает `whoami`. С неверным токеном вызов завершается ошибкой «токен недействителен». После перевыпуска токена прежняя ссылка перестаёт работать без перезапуска сервиса.
9. Структура каталогов `services/mcp-service/src` совпадает с backend по именам каталогов и модулей слоёв.
10. Для backend и mcp-service проходят `make format`, `make lint`, `make test` (покрытие не ниже 90%) и `basedpyright`. Тесты изолированы от сети и сервисов, в том числе тесты хэширования, перевыпуска, ошибок клиента backend и маскирования пути.
11. Скилл `mcp-smoke` и `mcp.json` присутствуют, smoke по скиллу пройден на пересобранных `make be` и `make mcp`. Оба контейнера оставлены запущенными и healthy.
