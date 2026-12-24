## ADDED Requirements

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

