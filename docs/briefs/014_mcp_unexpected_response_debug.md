# 014. Отладка «Получен неожиданный ответ сервера» в MCP

Режим: прямое поручение пользователя реализовать без change OpenSpec.

## MCP

### Первопричина
- Дословной фразы в `services/mcp-service` нет. Она живёт в `services/frontend/src/api/client.ts` (ответ вне 200/204/400/401 либо тело не проходит zod-схему). MCP-клиент увидел бы «Backend вернул неожиданный ответ» (статус вне 200/204/400/401) либо необработанную ошибку Pydantic (тело 200 не по схеме, `response.json()` не JSON).
- На локальной копии прод БД (alembic `006_integration_token`, 1 пользователь, 15 строк) прогнаны через MCP: whoami, get_table_schema, list/search/get_cosmetic, create/rename/delete_cosmetic, update_cosmetic_cell (число, null, справочник), create/update/pin/delete_column, set_dictionary_options, validate_formula, create_formula_column; через backend и nginx frontend — GET/POST `/api/auth/integration-token`. Все ответы корректны, сообщение не воспроизведено. Данные прода его не вызывают.
- Вывод: вероятная причина на проде — ответ не от backend (502/503/504 прокси при рестарте или таймауте, HTML вместо JSON). Это подтвердить без логов прода нельзя.

### Исправление
- `IntegrationClient`: сообщение содержит статус, метод и путь без query, заголовков и тела. Нарушение схемы ответа и не-JSON дают `ClientError` с именем схемы вместо необработанного исключения. Токен и тело в сообщения и логи не попадают.
- Тест `test_repository_errors` покрывает статус 500, не-JSON и неверную схему, токена нет в тексте и логах.

### Проверки
`make format`, `make lint`, `make test` (33 passed, 99.88%), basedpyright 0 errors, `make mcp` пересобран, `/health` ok, smoke-вызовы выше после пересборки проходят.

## Уточнение по присланному ответу GET /api/cosmetics

### Первопричина (воспроизведена)
Сообщение приходит из frontend, не из MCP. Backend отдаёт `endpoints` как `/api/cosmetics/rows/...`, а схема в `services/frontend/src/features/cosmetics/services/cosmetics.ts` сравнивала их с `apiRoot + путь`. При прод-сборке `VITE_API_BASE_URL=auto` `apiRoot` равен `https://api.<хост>/api`, сравнение не проходило и zod-проверка давала «Получен неожиданный ответ сервера». На пустом `VITE_API_BASE_URL` (локально) всё работало.
Присланный JSON проходит схему при пустой базе и падает при `https://api.example.com/api`.

### Исправление
В `cosmetics.ts` вместо `apiRoot` используется константа `endpointRoot = '/api'` (и для сохранения ячейки). Тест `cosmetics.test.ts` проверяет обе базы, до правки падал на абсолютной.
Проверки frontend: vitest 58 passed, tsc и eslint без ошибок. Образ frontend не пересобирался.
