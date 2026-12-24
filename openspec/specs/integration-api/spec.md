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

### Requirement: Чтение таблицы косметики через интеграционное API
Backend SHALL предоставлять под `/api/integrations/cosmetics` маршруты `GET /schema`, `POST /query`, `GET /rows/{row}` с авторизацией только по `X-Integration-Token`. Все колонки и строки MUST адресоваться по UUID, наименование — нулевым UUID `00000000-0000-0000-0000-000000000000`. Ответы SHALL иметь проекцию для LLM без ключей ячеек, стилей и ширин, пустые значения — null.

#### Scenario: Схема таблицы
- **WHEN** клиент вызывает `GET /api/integrations/cosmetics/schema` с действительным токеном
- **THEN** ответ содержит все колонки в порядке таблицы (наименование первой, формульные и справочные включены) с полями `uuid`, `title`, `type`, `editable`, `pinned`, `multiple`, `options` (`{uuid, label}`), `formula` (`{expression, revision}` либо null)
- **AND** состав колонок совпадает с `GET /api/cosmetics`

#### Scenario: Запрос строк
- **WHEN** клиент вызывает `POST /api/integrations/cosmetics/query` с телом `TableQuery`
- **THEN** ответ `{total, rows}` совпадает по составу и порядку строк с `POST /api/cosmetics/query`
- **AND** каждая строка имеет вид `{uuid, name, cells}`, где `cells` — значения по UUID колонок, значение справочника `{uuid, label}` (для множественного списком)

#### Scenario: Одна строка
- **WHEN** клиент вызывает `GET /api/integrations/cosmetics/rows/{row}` для своей строки
- **THEN** ответ содержит строку в том же формате
- **AND** для чужой или несуществующей строки ответ 400 со строковым `detail`

#### Scenario: Ошибки запроса
- **WHEN** запрос содержит чужой UUID колонки, неверное значение, недопустимое действие для типа или `limit` вне 1–100
- **THEN** ответ 400 со строковым `detail`, понятным для самокоррекции, данные не меняются

#### Scenario: Нет токена и изоляция
- **WHEN** запрос без токена или с неверным токеном
- **THEN** ответ 401 со строковым `detail`
- **AND** пользователь с другим токеном видит только свои данные
