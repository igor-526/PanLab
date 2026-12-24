---
name: mcp-smoke
description: Smoke MCP-сервиса PanLab на пересобранных make be и make mcp - выпуск токена, вызов инструментов через /t/<token>/mcp и Bearer, перевыпуск, проверка логов. Использовать после изменений mcp-service или /api/integrations.
---

# Smoke MCP

Дополняет [smoke](../smoke/SKILL.md) и [docs/instructions/smoke.md](../../../docs/instructions/smoke.md).
**Исключение из правила «smoke без скриптов»:** вызовы MCP выполняет консольный
клиент [scripts/mcp_call.py](scripts/mcp_call.py) на официальном пакете `mcp`,
потому что протокол MCP нельзя воспроизвести через curl. Остальные шаги —
командами в консоли.

## Подготовка

1. Из корня выполните `make be`, затем `make mcp`. MCP зависит от запущенного backend.
2. Определите адреса динамически, не из старых записей.
   ```sh
   BE=http://127.0.0.1:$(docker compose -p panlab-backend -f .docker-compose/docker-compose.backend.yml port backend-service 8000 | cut -d: -f2)
   MCP=http://127.0.0.1:$(docker compose -p panlab-mcp -f .docker-compose/docker-compose.mcp.yml port mcp-service 8000 | cut -d: -f2)
   curl -s $BE/health; curl -s $MCP/health
   ```
   Оба ответа `{"status":"ok"}`, контейнеры healthy.
3. Миграции: `docker exec panlab-backend-backend-service-1 uv run --no-sync alembic current` показывает `006_integration_token (head)`.

## Токен и mcp.json

1. Зарегистрируйте тестового пользователя и сохраните cookie (как в smoke backend):
   `curl -s -c /tmp/mcp.jar -H 'Content-Type: application/json' -d '{"email":"mcp-smoke@example.com","password":"<пароль>","first_name":"Smoke","last_name":"Mcp","middle_name":null}' $BE/api/auth/register`.
   Если пользователь уже есть, выполните `/api/auth/login`.
2. Выпустите токен и обновите `mcp.json` (токен лежит открыто, файл разрешён к коммиту, токен локальный):
   ```sh
   TOKEN=$(curl -s -b /tmp/mcp.jar -X POST $BE/api/auth/integration-token | python3 -c 'import json,sys;print(json.load(sys.stdin)["token"])')
   printf '{\n  "mcpServers": {\n    "panlab": {\n      "url": "%s/t/%s/mcp"\n    }\n  }\n}\n' "$MCP" "$TOKEN" > .agents/skills/mcp-smoke/mcp.json
   ```

## Проверки

Клиент запускается так: `uv run --project services/mcp-service python .agents/skills/mcp-smoke/scripts/mcp_call.py ...` (далее `CALL`).

1. `CALL list` по адресу из mcp.json выводит `whoami` с `readOnly=True`.
2. `CALL call whoami` возвращает JSON с email тестового пользователя, exit 0.
3. Bearer: `CALL --bearer "$TOKEN" --url $MCP/mcp list` и `call whoami` проходят.
4. Неверный токен: `CALL --url $MCP/t/pl_wrong/mcp call whoami` завершается с кодом 1 и сообщением «Токен интеграции недействителен или был перевыпущен».
5. Перевыпуск: повторный `POST /api/auth/integration-token` даёт новый токен, старая ссылка из mcp.json даёт ошибку без перезапуска mcp-service, после обновления mcp.json вызов проходит.
6. Backend: `GET $BE/api/integrations/me` с cookie без токена — 401, с `X-Integration-Token` без cookie — 200; `GET $BE/api/auth/integration-token` не содержит поля token; `DELETE` — 204, затем `exists=false`.
7. БД и логи: в таблице `integration_tokens` только `token_hash` (64 hex), `docker logs` обоих контейнеров не содержат значения токена (`docker logs <контейнер> 2>&1 | grep -c "$TOKEN"` равно 0), в логе MCP путь виден как `/t/***/mcp`.

После проверки оставьте оба контейнера запущенными и повторно проверьте `/health`.
Токен и пароль не копируйте в brief, в нём фиксируйте только коды и результаты.

