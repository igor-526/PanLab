# 012.1. Frontend: адрес API по режиму auto

Подготовка к деплою ([012_deploy.md](012_deploy.md)). В проде frontend и API живут на разных поддоменах, поэтому клиент должен обращаться к API на `api.<домен frontend>`. Паттерн совпадает с TeachLoom (`NEXT_PUBLIC_API_BASE_URL=auto`).

## Текущее поведение
- `src/config/api.ts` задаёт `apiRoot = '/api'`, `src/api/client.ts` строит URL от `window.location.origin` и шлёт `credentials: 'same-origin'`.
- `nginx.conf` контейнера проксирует `/api/` на `host.docker.internal:8809`.
- Service Worker (`vite.config.ts`) исключает из навигационного fallback только путь `/api`.

## Что сделать
1. Ввести переменную сборки `VITE_API_BASE_URL` (build-arg в Dockerfile, значение по умолчанию пустое).
   - Пусто: поведение как сейчас, относительный `/api` (локальная разработка, vite proxy, `make fe`, e2e).
   - `auto`: в браузере берётся `protocol//api.<hostname>` (если хост уже начинается с `api.`, он не дублируется), затем добавляется `/api`. Для localhost, IP-адресов и имён без точки режим `auto` не применяется, остаётся относительный `/api`.
   - Явный URL: используется как есть, без завершающего слэша.
2. `src/api/client.ts`: собирать URL из нового корня. Для запросов на другой origin ставить `credentials: 'include'`, для того же origin оставить `same-origin`.
3. Убрать из `nginx.conf` проксирование `/api/` и связанные map. Остаётся раздача статики и SPA fallback. `host.docker.internal` из `docker-compose.frontend.yml` убрать, если он больше не нужен.
4. Локальный стенд (`make fe`) должен продолжать работать с API. Для этого либо сохранить прокси в отдельной конфигурации nginx только для локального compose, либо собирать локальный образ с явным URL backend. Выбрать вариант, который не меняет прод-образ. Прод-образ собирается с `VITE_API_BASE_URL=auto` и не содержит прокси.
5. Тесты: юнит-тесты разбора режима (пусто, `auto`, `api.`-хост, localhost, IP, явный URL), проверка `credentials` для cross-origin, e2e локального стенда без регрессий. PWA: запросы к другому origin не перехватываются и не кэшируются Service Worker.
6. Обновить `docs/instructions/frontend.md` (переменная, режимы, правило что прод-образ собирается с `auto`).

## Backend: CORS для браузера (в рамках этой же задачи, роль backend)
- Запросы с `Content-Type: application/json` с другого origin требуют preflight. В `main.py` у `BrowserCorsMiddleware` сейчас не задан `allow_headers`, поэтому preflight с `Content-Type` будет отклонён. Добавить `allow_headers=["Content-Type"]` и тест на preflight.
- `allow_credentials=True` уже есть. Cookie ставятся с `samesite=lax` и `secure`, а `panlab.…` и `api.panlab.…` считаются одним site, поэтому cookie уйдут. Подтвердить это тестом/ручной проверкой, домен cookie не задавать (host-only на api-поддомене).
- `CORS_ORIGINS` в проде будет `["https://panlab.devil-on-the-wheel.ru"]`. `check_origin` для POST/DELETE принимает Origin из этого списка.

## Критерии готовности
- Образ frontend, собранный с `VITE_API_BASE_URL=auto`, на `https://panlab.devil-on-the-wheel.ru` обращается к `https://api.panlab.devil-on-the-wheel.ru/api/...`.
- Локальная разработка и `make fe` работают как раньше.
- `make format`, `make lint`, `make test`, затем `make be`, `make fe` и smoke проходят.

## Вне объёма
Workflow GitHub Actions, серверные скрипты, nginx хоста, сертификаты и секреты. Они делаются отдельно по [012_deploy.md](012_deploy.md).
