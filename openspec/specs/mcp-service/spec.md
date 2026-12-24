# mcp-service Specification

## Purpose

TBD - created by archiving change mcp-foundation. Update Purpose after archive.

## Requirements

### Requirement: Сервис MCP
Система SHALL содержать `services/mcp-service` без БД и сессий (stateless Streamable HTTP), обращающийся только к `/api/integrations` backend с заголовком `X-Integration-Token`. Структура каталогов `src` MUST повторять имена слоёв backend.

#### Scenario: Проверка состояния
- **WHEN** клиент вызывает `GET /health`
- **THEN** ответ 200 `{"status":"ok"}`

#### Scenario: Два способа авторизации
- **WHEN** клиент подключается к `/t/<token>/mcp` либо к `/mcp` с `Authorization: Bearer <token>`
- **THEN** оба адреса обслуживают один MCP-сервер, токен пробрасывается в backend на каждый запрос

#### Scenario: Инструмент whoami
- **WHEN** клиент вызывает `whoami` с действительным токеном
- **THEN** результат содержит данные пользователя из `GET /api/integrations/me`
- **AND** инструмент помечен `readOnlyHint=true`, описание на английском

#### Scenario: Недействительный токен
- **WHEN** backend отвечает 401, в том числе после перевыпуска токена
- **THEN** инструмент возвращает ошибку «токен недействителен или перевыпущен» без перезапуска сервиса

#### Scenario: Ошибка запроса
- **WHEN** backend отвечает 400 с `detail`
- **THEN** инструмент возвращает ошибку с тем же текстом

### Requirement: Секреты в журналах MCP
Сервис SHALL маскировать путь `/t/{token}/mcp` как `/t/***/mcp` и MUST NOT писать токен в логи и Sentry.

#### Scenario: Журнал доступа
- **WHEN** выполнен запрос по `/t/<token>/mcp`
- **THEN** в логах контейнера нет значения токена

### Requirement: Контейнер MCP
`make mcp` SHALL собирать и запускать контейнер `panlab-mcp:latest` на порту `${MCP_PORT:-8811}` в сети `panlab-backend_default` через `env_file` без секции `environment:`, контейнер MUST быть healthy.

#### Scenario: Запуск
- **WHEN** backend запущен и выполнен `make mcp`
- **THEN** контейнер healthy и `/health` отвечает 200
