# 012. Автоматический деплой на сервер

Деплой выполняется вне пайплайна агентов. Инфраструктурные детали (адреса, пользователи, порты) лежат локально в `.infra/docs/` и не коммитятся.

## Схема
Push в ветку `release` или ручной запуск → GitHub Actions: проверки → сборка образов `panlab-backend`, `panlab-frontend`, `panlab-mcp` → публикация в ghcr.io (теги `sha-<7 символов>` и `release`) → ssh на сервер от пользователя деплоя → `deploy.sh --tag <тег>`. Образы только скачиваются на сервере.

## Домены и порты (только 127.0.0.1)
- panlab.devil-on-the-wheel.ru → frontend, порт 4200
- api.panlab.devil-on-the-wheel.ru → backend, порт 9200
- mcp.panlab.devil-on-the-wheel.ru → mcp, порт 9201
- PostgreSQL, порт 5332, закрыт в ufw.

## Порядок
1. [012_1_frontend_api_auto.md](012_1_frontend_api_auto.md) — frontend с режимом `auto` и CORS backend (выполняет владелец проекта).
2. Сервер (один раз под root): каталоги, права docker, ufw, nginx, сертификат.
3. Скрипты на сервере: `deploy.sh`, env-файлы, БД. Без манифеста (один инстанс).
4. Репозиторий: workflow, секреты GitHub (SSH, ключ этой машины), Dockerfile при необходимости.
5. Первый запуск вручную и smoke через домены.
