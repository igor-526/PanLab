## Context

Backend авторизует пользователя cookie (access/refresh) через `current_user` в `depends/auth.py`, возвращая `(User, workspace UUID)`. `ProfileService.view(user, workspace)` формирует `Profile`. Ошибки — только 200/204/400/401 с `detail`. Последняя миграция — `005_formula`. MCP-клиенты не умеют cookies, поэтому нужны отдельный токен и отдельный префикс API.

## Goals / Non-Goals

**Goals:** безопасный токен интеграции; узкое API для MCP; stateless-сервис MCP, повторяющий слои backend; правила роли и smoke.
**Non-Goals:** деплой, OAuth, аудит, бизнес-инструменты, UI токена.

## Decisions

1. **Токен.** Формат `pl_` + `secrets.token_urlsafe(32)`. Хэш SHA-256 hex без соли хранится в `integration_tokens.token_hash` (уникальный). Открытое значение возвращается только в ответе `POST`. Генерация и хэширование — инфраструктурный адаптер `utils/integration_tokens.py` с протоколом `IntegrationTokenCodecProtocol` в `core/protocols/utils/`, DI в `depends/utils.py`. Поиск идёт по хэшу через уникальный индекс БД. Если где-то сравниваются секреты в Python, используется `hmac.compare_digest`.
2. **Таблица** `integration_tokens`: `uuid` (PK, публичный идентификатор), `user_uuid` (UNIQUE, FK на пользователя с `ON DELETE CASCADE`), `token_hash String(64)` (UNIQUE), `created_at`, `rotated_at` nullable (UTC). Без доменных `CheckConstraint`. Миграция `006_integration_token`, `alembic current` совпадает с head. Перед написанием модели backend сверяет тип ключа пользователя с `models/user.py`.
3. **Слои backend.**
   - Entity `IntegrationToken` (данные).
   - `IntegrationTokenRepositoryProtocol` и `IntegrationTokenRepository` (`by_user`, `by_hash`, `save`, `delete`), SQL только в репозитории.
   - `IntegrationTokenService` — владелец операций `status`, `issue` (создание или перевыпуск), `revoke`, `authenticate`. Зависимости: `IntegrationTokenRepositoryProtocol`, `UserRepositoryProtocol`, `IntegrationTokenCodecProtocol`. `authenticate(token)` находит строку по хэшу, затем пользователя через `UserRepositoryProtocol.by_uuid`, проверяет `is_active`, иначе `UnauthorizedError`. Фабрика `get_integration_token` в `depends/services.py`.
   - API-схемы в `core/schemas/api/integration_token.py`: `IntegrationTokenStatus {exists, created_at, rotated_at}` (даты null при `exists=false`) и `IntegrationTokenIssued {token, created_at, rotated_at}`. Формы ответов различаются, одной схемы недостаточно.
   - `GET /api/integrations/me` возвращает существующую схему `Profile` через `ProfileService.view`, новый тип не создаётся.
4. **Эндпоинты** `/api/auth/integration-token`: `GET` под `current_user`, `POST` и `DELETE` под `current_user_for_update` (блокировка строки пользователя сериализует параллельные выпуски). Коды 200/200/204, 401 без сессии. Перевыпуск обновляет `token_hash` и `rotated_at` в одной транзакции, старый токен перестаёт находиться сразу.
5. **Интеграционная авторизация.** `integration_user` в `depends/auth.py` читает `X-Integration-Token`, вызывает `IntegrationTokenService.authenticate`, возвращает `(User, UUID)`. Отсутствие или неизвестное значение — 401 с `detail`. Роутер `api/integrations.py`, префикс `/api/integrations`, тег «Интеграции», cookie не читаются. Зависимость токена нужна только `integration_user`.
6. **Секреты в логах.** Backend проверяет логирование и `before_send` Sentry в `utils/configure_sentry.py` и добавляет удаление `X-Integration-Token`, `Authorization` и значения токена, если этого нет. Покрывается тестом.
7. **mcp-service.** Каталоги `src/{api,core/{services,protocols/{repositories,utils},schemas/{api,projections},entities},depends,repositories,utils}` повторяют имена backend. Python 3.15.3, `uv`, пакет `mcp` (FastMCP, Streamable HTTP, stateless, JSON-ответы), `httpx`, `pydantic-settings`, `sentry-sdk`. Настройки только из `.env`: `BACKEND_URL`, `ENVIRONMENT`, `DEBUG`, Sentry.
   - Маршруты: `GET /health`, `/mcp` (Bearer) и `/t/{token}/mcp`. ASGI-middleware кладёт токен в `contextvars` и переписывает путь `/t/{token}/mcp` на `/mcp`, чтобы один MCP-сервер обслуживал оба адреса. Журнал доступа маскирует путь как `/t/***/mcp`, ошибки логируются без токена и заголовков.
   - Слои: инструмент регистрируется в `api/`, логика в `core/services/whoami_service.py` (`WhoamiService`), протокол `BackendClientProtocol` в `core/protocols/repositories/`, httpx-клиент `BackendRepository` в `repositories/backend_repository.py` (общий `httpx.AsyncClient`, таймауты, `X-Integration-Token`). Токен запроса отдаёт `depends/auth.py`.
   - Ошибки: backend 400 → ошибка инструмента с тем же `detail`; 401 → «Токен недействителен или перевыпущен»; прочие сбои логируются без токена. Токен не кэшируется, поэтому перевыпуск действует без перезапуска.
   - `whoami`: английское описание, `readOnlyHint=true`, `GET /api/integrations/me`. Модели Pydantic mcp-service имеют русские docstring и `Field(default=..., description=...)`. Проекция `Whoami` — в `core/schemas/projections/`, потребители импортируют из `core.schemas`.
8. **Docker и Makefile.** `docker-compose.mcp.yml` по образцу frontend: образ `panlab-mcp:latest`, порт `${MCP_PORT:-8811}:8000`, healthcheck `/health`, внешняя сеть `panlab-backend_default`, только `env_file`. Корневой Makefile: `DC_MCP`, `mcp`, `mcp-stop`, `mcp-attach`, `mcp-build`, `mcp-build-nc`; `format/lint/test` вызывают и mcp-service. Makefile сервиса повторяет цели backend. `make mcp` требует запущенный backend.
9. **Роль и скилл.** `agents/mcp.md` владеет mcp-service, `docs/instructions/mcp.md`, `docker-compose.mcp.yml`, `mcp-smoke`. Интеграционное API и токен остаются у backend. После изменений MCP или `/api/integrations` пересобрать `make mcp` и пройти smoke. Скилл `mcp-smoke` хранит открытый локальный токен в `mcp.json` (разрешён к коммиту) и `scripts/mcp_call.py` на официальном клиенте; исключение из правила «smoke без скриптов» фиксируется в скилле и `docs/instructions/smoke.md`.
10. **Новые типы.** Две схемы токена, entity, протокол кодека и проекция `Whoami`. Остальное переиспользуется.

## Risks / Trade-offs

- Токен в URL попадает в логи reverse-proxy. Смягчение: документируется требование не логировать `/t/*`; сервис маскирует путь.
- Хэш без соли допустим из-за 256 бит энтропии токена.
- Python 3.15.3 может не поддерживаться пакетом `mcp` или базовым образом. Backend проверяет при сборке, при несовместимости возвращает вопрос planner.
- Токен вечный и даёт запись. Смягчение: мгновенный перевыпуск и отзыв.

