# Backend PanLab

В `services/backend/src/main.py` находится приложение FastAPI с маршрутами
[GET /health](api-health.md), `/api/auth`, `/api/knowledge` и `/api/cosmetics`. Точка входа Uvicorn — `main:app`. Контейнер
слушает порт 8000, Docker публикует его на порту 8809. После финальных правок
и каждого исправления контейнера выполняйте `make be` и [smoke](smoke.md) на
обновлённом контейнере в объёме профиля gate ([проверки](../../.agents/skills/backend/checks.md)).
Оставьте его запущенным и проверьте доступность `/health`. Compose 2.24.0 или новее поддерживает
необязательный `env_file` для `services/backend/.env`.

## Слои

| Пакет внутри src | Назначение |
| --- | --- |
| `api`, `depends` | HTTP-маршруты и сборка зависимостей |
| `core/services`, `core/entities` | Бизнес-операции, данные и доменная валидация |
| `core/schemas/api`, `core/schemas/projections` | Публичные схемы и внутренние проекции |
| `core/protocols/repositories`, `core/protocols/utils` | Контракты репозиториев и инфраструктуры |
| `models`, `repositories` | Таблицы и запросы к БД |
| `utils`, `seeds` | Инфраструктурные адаптеры и источники начальных данных |

Сервис получает зависимости через протоколы. HTTP-маршрут передаёт операцию
профильному сервису. Технический маршрут здоровья не требует сервисов.

## Разделы

| Тема | Файл |
| --- | --- |
| Настройки, Sentry, запуск, миграции с хоста | [backend-setup.md](backend-setup.md) |
| API учётной записи, cookies, HTTP-контракт | [backend-auth.md](backend-auth.md) |
| API базы знаний и сидирование | [backend-knowledge.md](backend-knowledge.md) |
| API косметики, фильтрация, справочники и формулы | [backend-cosmetics.md](backend-cosmetics.md) |

Архитектурные правила backend — в [skill backend](../../.agents/skills/backend/SKILL.md).
