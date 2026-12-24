# integration-api Specification

## Purpose

TBD - created by archiving change mcp-foundation. Update Purpose after archive.

## Requirements

### Requirement: Токен интеграции
Система SHALL хранить у пользователя не более одного бессрочного токена интеграции формата `pl_` + 32 случайных байта в urlsafe-base64. В БД MUST храниться только SHA-256 hex хэш. Открытое значение MUST возвращаться только в ответе выпуска.

#### Scenario: Выпуск и повторный выпуск
- **WHEN** авторизованный пользователь вызывает `POST /api/auth/integration-token`
- **THEN** ответ 200 содержит `token` с префиксом `pl_`, `created_at` и `rotated_at`
- **AND** повторный вызов возвращает новый токен, прежний сразу даёт 401 на `/api/integrations/me`

#### Scenario: Состояние без значения
- **WHEN** пользователь вызывает `GET /api/auth/integration-token`
- **THEN** ответ содержит `exists`, `created_at`, `rotated_at` и не содержит токена

#### Scenario: Отзыв
- **WHEN** пользователь вызывает `DELETE /api/auth/integration-token`
- **THEN** ответ 204, затем `GET` возвращает `exists=false`, а токен даёт 401

#### Scenario: Без сессии
- **WHEN** клиент без cookie вызывает любой из трёх маршрутов токена
- **THEN** ответ 401 со строковым `detail`

#### Scenario: Параллельные вызовы
- **WHEN** одновременно приходят несколько `POST` одного пользователя
- **THEN** строка блокируется через `current_user_for_update`, уникальность не нарушается, действует последний выданный токен

#### Scenario: Удаление пользователя
- **WHEN** пользователь удаляется
- **THEN** его токен удаляется каскадом

### Requirement: Интеграционное API
Backend SHALL предоставлять префикс `/api/integrations` с тегом «Интеграции». Авторизация MUST выполняться только по заголовку `X-Integration-Token`, cookie MUST игнорироваться.

#### Scenario: Профиль по токену
- **WHEN** клиент без cookie вызывает `GET /api/integrations/me` с действительным токеном
- **THEN** ответ 200 содержит те же поля, что `/api/auth/me` (`Profile`)

#### Scenario: Нет токена
- **WHEN** запрос содержит только cookie или неизвестный токен
- **THEN** ответ 401 со строковым `detail`

### Requirement: Защита токена в журналах
Backend SHALL исключать токен и заголовок `X-Integration-Token` из логов и событий Sentry.

#### Scenario: Журналы
- **WHEN** выполняются запросы с токеном
- **THEN** значение токена не встречается в логах контейнера backend и в обработанном событии Sentry
