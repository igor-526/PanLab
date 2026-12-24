# Backend: запуск, настройки и миграции

## Настройки и Sentry

Compose передаёт переменные из `services/backend/.env`. Шаблон
`.env.example` содержит те же ключи с безопасными значениями.
`APP_TITLE` задаёт заголовок OpenAPI. `DEBUG` и `SKIP_MIGRATIONS` управляют
защитой cookies и запуском миграций соответственно (см. ниже).

Класс `SentrySettings` в `src/settings.py` читает переменные с префиксом
`SENTRY_`. По умолчанию SDK отключён. Для отправки ошибок установите
`SENTRY_ENABLED=true`, задайте `SENTRY_DSN` и выполните `make be`.
Если DSN отсутствует при включённом мониторинге, приложение не запустится.

- `SENTRY_ENVIRONMENT` задаёт окружение Sentry. При пустом значении
  используется `ENVIRONMENT`, по умолчанию `development`.
- `SENTRY_RELEASE` позволяет указать версию выпуска.
- `SENTRY_TRACES_SAMPLE_RATE` задаёт долю новых трассировок от 0 до 1.
  По умолчанию она равна 0.

SDK подключает FastAPI и SQLAlchemy до регистрации маршрутов.
Сбор тел HTTP-запросов отключён.

## Запуск авторизации

1. Если локальных файлов ещё нет, скопируйте `.docker-compose/.env.example` в
   `.docker-compose/.env` и `services/backend/.env.example` в `services/backend/.env`.
   Задайте одинаковые `POSTGRES_USER` и непустой `POSTGRES_PASSWORD` в обоих
   файлах. Значение `POSTGRES_NAME` инфраструктуры должно совпадать с
   `POSTGRES_DB` backend. Для контейнера укажите `POSTGRES_HOST=db` и порт 5432.
2. В окружении backend задайте `JWT_SECRET_KEY`. Используйте отдельный случайный
   ключ PanLab из менеджера секретов с энтропией не менее 256 бит. Ключ нужен
   при запуске, минимальная длина 32 символа. Подпись — `JWT_ALGORITHM=HS256`.
   При замене ключа действующие сессии станут недействительными.
3. Для локального HTTP задайте `DEBUG=true`. На стенде с HTTPS оставьте
   `DEBUG=false` для установки Secure cookies. Не публикуйте .env, токены или
   пароли в логах. Оба режима возвращают одинаковые безопасные сообщения об ошибках.
4. Из корня выполните `make infra`, затем `make be`. При заданном пароле БД
   контейнер до запуска Uvicorn применит `alembic upgrade head`. На существующем
   томе действуют ранее установленные реквизиты PostgreSQL. Для внешнего управления
   миграциями укажите `SKIP_MIGRATIONS=true`. Если пароль БД пуст, автоматические
   миграции пропускаются. При пустом списке источников сидирования можно проверить
   здоровье процесса без PostgreSQL. Учётным записям нужна БД с актуальной схемой.

### Если PostgreSQL уже запущен отдельным проектом

Не запускайте второй экземпляр через `make infra`. Проверьте сети и публикацию
действующего контейнера командами `docker ps` и `docker port panlab-db 5432`.
В локальном WSL-стенде PostgreSQL проекта `panlab-infra` доступен через
порт хоста 5472. Прямое соединение с `panlab-db:5432` на этом стенде
завершается по таймауту. Для доступа к опубликованному порту Compose backend
задаёт `host.docker.internal` через `host-gateway`.

На этом стенде БД также подключена к сети `panlab-backend_default`. Если
контейнер БД пересоздали, проверьте подключение через
`docker network inspect panlab-backend_default`. Для восстановления связи
используйте `docker network connect panlab-backend_default panlab-db`
только при отсутствии этой связи. Исходная сеть `panlab_network` сохраняется.
В локальном `services/backend/.env` укажите `POSTGRES_HOST=host.docker.internal`
и `POSTGRES_PORT=5472` либо актуальный опубликованный порт. Затем выполните
`make be`. Этот способ требует доступности порта со стороны Docker gateway.
Для стандартного запуска с `make infra` оставьте `db:5432`.

### Миграции с хоста

Из каталога `services/backend` можно применить миграции на хосте. Подставьте
вместо 5473 фактический `EXPOSE_DB_PORT`. Перед обновлением убедитесь, что
команда обращается к нужному экземпляру PostgreSQL.

```sh
POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5473 PYTHONPATH=src uv run --env-file .env alembic upgrade head
POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5473 PYTHONPATH=src uv run --env-file .env alembic current
```
