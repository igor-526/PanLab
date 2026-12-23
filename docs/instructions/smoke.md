# Проверка запущенного backend

В локальной среде выполните `make be`. Для уже работающей среды сначала
уточните публикацию порта и состояние контейнера из корня проекта.

```sh
docker compose -p panlab-backend -f .docker-compose/docker-compose.backend.yml ps
BASE_URL=http://127.0.0.1:8809
curl -i "$BASE_URL/health"
curl -fsS "$BASE_URL/openapi.json"
curl -i "$BASE_URL/unknown"
```

При другой публикации замените адрес. Убедитесь, что контейнер в состоянии
`healthy`, [health](api-health.md) возвращает HTTP 200 и `{"status":"ok"}`,
в OpenAPI указан PanLab и единственная операция `GET /health`.
Неизвестный путь должен вернуть HTTP 404. Повторите запуск и проверку
на локальном стенде. Не публикуйте переменные окружения и секреты в отчёте.
