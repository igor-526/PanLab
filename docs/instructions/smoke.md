# Проверка запущенного backend

Используйте локальный стенд с [настроенным backend](backend.md#запуск-авторизации).
После последних изменений всегда пересобирайте и запускайте контейнер.
При каждом последующем исправлении повторяйте весь цикл. Проводите smoke
только на пересобранном `backend-service`. Запуск Uvicorn на хосте не заменяет
проверку контейнера. Не перезапускайте общие сервисы, не пересоздавайте сети
и не удаляйте тома.

## Сборка и определение адреса

Выполняйте команды из корня проекта. При ошибке доступа к Docker в WSL
сопоставьте `id -nG` и `id -nG "$(id -un)"`. Если пользователь уже входит
в группу docker, а запущенная оболочка её ещё не получила, откройте свежую
сессию того же пользователя в том же дистрибутиве. Например, из WSL выполните
`/mnt/c/Windows/System32/wsl.exe -d "$WSL_DISTRO_NAME" -u "$(id -un)" --cd "$PWD"`.
В новой сессии проверьте `docker ps`. При недоступном стенде зафиксируйте
причину и сообщите router. Не выдавайте локальные тесты за контейнерный smoke.

После всех правок исполнитель backend выполняет в корне проекта

```sh
make be
```

Дождитесь успешной сборки и запуска. Исполнитель и quality gate независимо
определяют контейнер, образ и адрес. Сверьте ID образа запущенного контейнера
с ID собранного образа и убедитесь, что статус — healthy. Сборка из кэша
при неизменном содержимом образа может сохранить прежний ID.

```sh
docker compose -p panlab-backend -f .docker-compose/docker-compose.backend.yml ps
CONTAINER_ID=$(docker compose -p panlab-backend -f .docker-compose/docker-compose.backend.yml ps -q backend-service)
docker inspect --format '{{.Id}} {{.Image}} {{.State.Health.Status}}' "$CONTAINER_ID"
docker image inspect --format '{{.Id}}' panlab-backend:latest
BASE_URL="http://$(docker compose -p panlab-backend -f .docker-compose/docker-compose.backend.yml port backend-service 8000 | sed 's/^0\.0\.0\.0:/127.0.0.1:/')"
```

## Проверка API и миграций

Проверьте подключение контейнера к PostgreSQL на тестовом стенде.
Выполните миграции до head при запуске backend или примените их заранее при
отдельном управлении миграциями. При другой публикации порта используйте
доступный с хоста адрес этого контейнера.

```sh
docker compose -p panlab-backend -f .docker-compose/docker-compose.backend.yml exec -T backend-service uv run --no-sync alembic current
curl -fsS "$BASE_URL/health"
curl -fsS "$BASE_URL/openapi.json"
curl -fsS "$BASE_URL/api/auth/settings"
curl -i "$BASE_URL/api/auth/me"
curl -i "$BASE_URL/unknown"
```

Убедитесь, что текущая ревизия соответствует head. Сверьте ответы.

- [GET /health](api-health.md) — 200 и `{"status":"ok"}`.
- OpenAPI — health и восемь операций учётной записи, ответы только 200, 204,
  400, 401.
- Настройки — 200 и флаг доступности регистрации. GET /me без cookies — 401,
  неизвестный путь — 400. В обоих случаях единственное поле — строковый `detail`.

На изолированном стенде с тестовой БД пройдите
[операции учётной записи](backend.md#api-учётной-записи) с браузерными cookies.
Проверьте регистрацию с автовходом и отклонение дубликата, запрос профиля,
изменение данных, смену пароля, недействительность старых cookies, обновление
и выход. Проверьте повторный вход новым паролем. Сверяйте только атрибуты
cookies, статусы и состав полей. На HTTP потребуется локальная настройка DEBUG.
Не выводите в журнал токены, пароли, DSN и персональные данные.

## Передача результата

Оставьте обновлённый контейнер запущенным. После последнего сценария
повторно проверьте его состояние и доступность через тот же порт.

```sh
docker inspect --format '{{.State.Running}} {{.State.Health.Status}}' "$CONTAINER_ID"
curl -fsS -w '\nHTTP %{http_code}\n' "$BASE_URL/health"
```

Ожидаются `true healthy`, HTTP 200 и `{"status":"ok"}`. Запишите в brief
время сборки, коды завершения команд, ID контейнера и образа, адрес, статус
миграций, результаты сценариев и финальную проверку доступности.
