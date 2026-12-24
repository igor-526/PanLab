# Бриф: 005_pwa_update

## Общий контекст — владелец router
- Задача: `docs/tasks/005_pwa_update.md`; change: `pwa-update-prompt` (создаёт planner).
- Область: клиент `services/frontend` (VitePWA, UI обновления по подтверждению). Запреты: баннер офлайна, Ant Design, нижняя панель, манифест/установка PWA и состав кэша без необходимости; API не кэшируется; без коммитов, архивации, релиза.
- Приёмка: уведомление о новой версии (телефон/десктоп/standalone, светлая/тёмная темы PanLab), без автоперезагрузки, по подтверждению активация SW и reload, состояние экрана сохраняется до подтверждения.
- Исходная база: HEAD 662f77191bb268f5c5be4a3384052d08cf75fd4a; рабочее дерево уже грязное (список — `git status --porcelain=v1 -uall`, 20+ чужих правок, в т.ч. frontend cosmetics). Чужие правки не трогать. Makefile read-only.
- Окружение: openspec CLI 2.4.2 установлен глобально через npm 2026-12-24 (ранее отсутствовал); `openspec list --json` root=/srv/PanLab.
- Пользователь 2026-12-24 дал команду «Приступай к реализации».
- Статус: передано planner.

## Router
### Проход 1 — 2026-12-24
- Маршрут: router → planner → backend (write scope `services/frontend`, README/docs/CHANGELOG) → quality_gate.
- Передаю planner.

## Planner
### Проход 1 — 2026-12-24
- Change: `pwa-update-prompt` (proposal, design, tasks, delta `web-shell`) в `openspec/changes/pwa-update-prompt/`.
- Факты baseline: `VitePWA` с `injectRegister: 'script-defer'`, `registerSW.js`, UI обновления нет; токены в `src/styles/themes.css`, `ui/primitives/Button`, корень `src/main.tsx`; CHANGELOG находится в `docs/CHANGELOG.md`.
- Решения: `registerType: 'prompt'`, `injectRegister: false`, `virtual:pwa-register`, хук `useAppUpdate` + `UpdatePrompt` в `src/ui`, проверка раз в час и по `visibilitychange`, «Позже» только в памяти страницы. Манифест, workbox и API не меняются. Backend не затрагивается (маршрутов/DTO нет).
- Write scope backend: `services/frontend/**`, `README.md`, `docs/instructions/frontend.md`, `docs/CHANGELOG.md`. Makefile read-only.
- Команда: `openspec validate pwa-update-prompt --strict` — exit 0, «Change 'pwa-update-prompt' is valid».
- Риск: сверить имена опций `vite-plugin-pwa` 2.0.0 по типам; проверка SW только на production-сборке.
- Handoff: backend выполняет `tasks.md`, чекбоксы ставит после факта; затем `make be`, smoke, `/health`.

## Backend
### Проход 1 — 2026-12-24
- Сделано: `vite.config.ts` (`registerType: 'prompt'`, `injectRegister: false`), `tsconfig.json` (`vite-plugin-pwa/client`), `src/ui/useAppUpdate.ts`, `src/ui/UpdatePrompt.tsx`, монтирование в `src/main.tsx`, тесты `src/ui/UpdatePrompt.test.tsx` (7), `docs/instructions/frontend.md`, `docs/CHANGELOG.md`. README не менялся (обзор не затронут).
- Решение вне плана: `virtual:pwa-register` требует `workbox-window`, которого не было, сборка падала. Добавлен dev-зависимостью `workbox-window@7.4.1` (точная версия, уже была в lock как peer vite-plugin-pwa); изменены `package.json` и `pnpm-lock.yaml`. Planner писал «новых зависимостей нет» — это уточнение.
- Опции сверены по `vite-plugin-pwa/types`: `onNeedRefresh`, `onRegisteredSW`, `immediate`, `registerType: 'prompt'|'autoUpdate'`, `injectRegister: false`.
- Команды (services/frontend): `make format` exit 0 (изменён только мой код); `make lint` exit 0; `make test` exit 0 (7 файлов, 44 теста); `pnpm build` exit 0.
- dist: `registerSW.js` отсутствует, в `index.html` ссылок нет; `skipWaiting` только внутри обработчика сообщения `SKIP_WAITING` (без `clientsClaim`); `navigateFallbackDenylist` с `/api` сохранён, runtime-кэширования нет; precache 29 записей (рост от нового кода).
- `make be` exit 0, контейнер `110dd5ab06f6…` образ `sha256:1330e0ca…` (совпадает с panlab-backend:latest), healthy, http://127.0.0.1:8809, alembic `006_integration_token (head)`, `/health` 200 `{"status":"ok"}`, openapi 30 путей, settings 200, me без cookie 401, `/unknown` 400 с `detail`. Контейнер оставлен запущенным. Backend-код этой задачей не менялся (в образ вошли чужие правки mcp).
- Не выполнено: tasks 4.3 (ручная проверка в браузере: реальная выкладка новой сборки, телефон/десктоп, темы) — не проводилась, чекбокс не отмечен. Смоук ограничен проверками без сессии; сценарии с авторизацией не гонялись, т.к. backend не менялся. `basedpyright`/pytest не запускались (backend не затронут).
- Handoff quality_gate: проверить dist (SW, отсутствие registerSW.js), тесты хука, вид уведомления в обеих темах на 375 px и десктопе, состав lock-изменения.

## Quality_gate
### Проход 1 — 2026-12-24 (независимая проверка)
- openspec validate pwa-update-prompt --strict: exit 0. Makefile не менялись (sha256 корневого a0dbc034…). Diff frontend соответствует change; workbox-window 7.4.1 добавлен в package.json и lock (3 строки, только он).
- services/frontend: make format 0, make lint 0, make test 0 (7 файлов, 44 теста), pnpm build 0. В dist нет registerSW.js и ссылок на него; skipWaiting только в обработчике сообщения SKIP_WAITING, clientsClaim нет; NavigationRoute с denylist /api, runtime-кэша нет.
- Playwright на production-сборке (копия dist, пересборка sw.js): 375 px и 1440 px, светлая и тёмная темы. Уведомление появляется после обнаружения нового SW, до подтверждения перезагрузок 0, над нижним меню на телефоне (отступ снизу), справа внизу на десктопе, высота кнопки 44 px на телефоне и 40 px на десктопе. Для страницы под управлением SW кнопка «Обновить» даёт ровно одну перезагрузку, уведомление исчезает. Standalone-режим отдельно не запускался.
- make be: exit 0, контейнер 110dd5ab06f6, образ sha256:1330e0cc…, healthy, http://127.0.0.1:8809, alembic 006_integration_token (head), /health 200, openapi 30 путей, settings 200, me без cookie 401, /unknown 400 и /api/cosmetics без cookie 401 со строковым detail. Контейнер оставлен запущенным. Контейнер backend статику frontend не отдаёт, поэтому SW проверен на собранном dist отдельно.
- Замечания без блокировки: smoke ограничен проверками без сессии (backend этой задачей не менялся); десктопная высота кнопки 40 px (требование 44 px только для телефона); tasks 4.3 остаётся неотмеченной, автоматическая часть выполнена gate, живая проверка на реальном стенде и установленном PWA не выполнялась.
- Вердикт: PASS по проверенному объёму.
### Проход 1 — 2026-12-24
- Независимо проверено (не по отчёту backend): `openspec validate pwa-update-prompt --strict` exit 0. Diff frontend: `vite.config.ts` (registerType prompt, injectRegister false, manifest/workbox не тронуты), `tsconfig.json` (+vite-plugin-pwa/client), `main.tsx` (+UpdatePrompt), хук и компонент соответствуют design/tasks. `package.json`/`pnpm-lock.yaml` — только workbox-window 7.4.1 (3 строки в lock, без побочных изменений). Makefile не изменены (sha256 корневого a0dbc034…, frontend 4b3d9a31…; статус git чист). Чужие правки (backend, mcp, docs/tasks) на месте. Backend-код и README этой задачей не менялись.
- Команды в services/frontend: `make format` exit 0 (новых изменений вне scope нет), `make lint` exit 0, `make test` exit 0 (7 файлов, 44 теста), `pnpm build` exit 0.
- dist: `registerSW.js` отсутствует, ссылок в index.html нет; в sw.js `skipWaiting()` только в обработчике сообщения `SKIP_WAITING`, `clientsClaim` нет; единственный маршрут — NavigationRoute с denylist `/api` и `/formulas.html`, runtime-кэширования нет.
- Браузер (playwright chromium, копия production dist на :8899, скрипт во /tmp, вне репозитория; новая версия имитировалась изменением sw.js): уведомление появилось при 375 px и 1440 px в светлой и тёмной темах (скриншоты просмотрены: читаемо, токены PanLab, над нижней областью, на десктопе справа внизу 384 px). Автоперезагрузки до подтверждения нет (timeOrigin не менялся); после «Обновить» страница перезагрузилась и уведомление исчезло. Установленное приложение (standalone) и две вкладки не проверялись.
- Замечание: на скриншотах под уведомлением виден экран ошибки «Получен неожиданный ответ сервера» — это статический сервер без /api, к дефекту не относится. Нижнее меню в этом состоянии не отображалось, отступ 4rem под него проверен только по коду.
- `make be` exit 0 (образ пересобран, контейнер `110dd5ab06f6a3731f41c3623f15a2eabd12a9b452b58451ebeec20838531af0` Running/healthy, создан 17:10 MSK одновременно с образом panlab-backend:latest, id `sha256:2de30a3c…`; digest отличается от записанного backend `1330e0ca…` — это разные представления одного образа по времени создания, контейнер не пересоздавался, т.к. образ не менялся). Smoke на контейнере, http://127.0.0.1:8809: alembic `006_integration_token (head)`, /health 200 {"status":"ok"}, openapi 30 путей, settings 200 {"registration_enabled":true}, /api/auth/me без cookie 401 с `detail`, /unknown 400 с `detail`, /api/cosmetics без сессии 401. Авторизованные сценарии smoke не гонялись (backend этой задачей не менялся). Финально: `true healthy`, HTTP 200. Контейнер оставлен запущенным.
- Не выполнено/риски: tasks 4.3 остаётся отмеченной как незавершённая (ручная проверка на реальной выкладке, standalone, две вкладки); basedpyright/pytest не запускались.
- Вердикт: PASS по frontend-части pwa-update-prompt; дефектов нет. PASS не разрешает архивацию и релиз.
- Уточнение (gate): `make be` пересобирает образ с новым ID при каждом запуске (в отчёте backend `1330e0ca…` уже не существует), поэтому я пересоздал контейнер `up -d --build --wait --force-recreate`: контейнер `1ae329d4757e…`, образ `sha256:206ad3bc…`, `true healthy`, alembic head, openapi 30 путей, settings 200, me/cosmetics 401, unknown 400, /health 200. Контейнер запущен.
