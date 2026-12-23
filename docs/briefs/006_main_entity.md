# Бриф 006_main_entity

## Общий контекст — владелец router

Постановка в docs/tasks/006_main_entity.md. Реализация и проверка всех критериев без выпуска, коммита или архивации. Адреса определяются при smoke.
Исходный HEAD, статус и SHA256
```
b99684034bd9b35df995506036fc9fd3e041db9d
?? docs/tasks/006_main_entity.md
?? docs/tasks/007_knowledge_layout.md
a0dbc0348a5c040e1837163f3ce960ad2215fc8e79acbf04ed7f961acc65bcae  Makefile
e5ad664251641a5a76d3a1308b875d399d89705e7f67bbd37fa4d8cb67cee594  services/backend/Makefile
43638ac92e6ba0a8078fbe3a1da13f77e1b3748fc17e8112eab3ac79d514e277  docs/tasks/006_main_entity.md
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  docs/tasks/007_knowledge_layout.md
```

## Правила совместного заполнения

Каждый дополняет только свою секцию с датой, командами, результатами и передачей.

## Router

### Проход 1 — 2026-12-23

Planner готовит change add-main-entity. После строгой проверки backend и frontend работают в отдельных каталогах. Интегратор отвечает за проверки и передачу quality_gate. Исходные файлы задач и Makefile защищены.

По записи Planner проверена готовность add-main-entity (strict, exit 0).
Переданы разделы 1 и 3 интегратору backend (сервер, README, инструкции API,
CHANGELOG, отметки tasks), раздел 2 исполнителю Backend UI (клиент, его
инструкции и браузерная проверка). Общие проверки после обеих частей.

В область интеграции добавлена инструкция smoke. После уточнения диапазонов
чисел у Planner интегратор сообщил об успешных проверках, сборке и smoke.
UI сообщил о 10 успешных сценариях Playwright. Передано quality_gate.

### Завершение — 2026-12-23

После PASS пользователь поручил синхронизацию, архив, коммит и push в main.
Planner подтвердил синхронизацию cosmetics и web-shell, архивирование
add-main-entity и строгую проверку 6/6. Интегратор подтвердил повторную
сборку, smoke и HTTP 200 на /health. Перед публикацией git fetch origin main
вернул 0, расхождений не было. В git diff --cached --check одно предупреждение
о пустой строке в конце архивной дельты web-shell, оригинал сохранён.
git commit завершился с кодом 0, основной коммит
`778427edbac74223abec80decffddfd202f88d64`. Бриф фиксируется отдельно.
Задача 007 исключена из публикации. Версия и теги без изменений.

## Planner

### Проход 1 — 2026-12-23

Подготовлен `openspec/changes/add-main-entity` по задаче 006. В текущем
CosmeticsPage пустой экран, поэтому изменён сценарий web-shell в дельте,
добавлена спецификация cosmetics. Основные спецификации не затронуты.
CLI из кэша npm. `openspec list --json` (0), корень /srv/PanLab.
`openspec new change add-main-entity` (0), `openspec status --change add-main-entity`
(0, 4/4), `openspec validate add-main-entity --strict` (0, valid).

Передача backend и UI. Контракт запросов, ответов, DTO, владельцы операций,
зависимости и границы ресурсов указаны в design.md. Регистрировать статический
путь /columns/order до /columns/{column}. Для клиента проверить нулевой UUID
основной колонки и обновление данных после 204. Серверу — раздел 1 tasks.md
и services/backend, клиенту — раздел 2 и services/frontend, интегратору —
раздел 3, документация и отметки tasks по фактам. Приёмка по семи пунктам
постановки и обеим дельтам, включая смену ключа и границу суток.

### Проход 2 — 2026-12-23

В design.md уточнены пределы JSON для совместимости с клиентскими z.int()
и z.number(), а также длина индексируемого ключа с суффиксом (2048 ASCII).
Передано runtime для повторной проверки пунктов 1.2 и 1.3, включая отказ
с 400 при переполнении. `openspec validate add-main-entity --strict` (0, valid).

### Проход 3 — 2026-12-23

По команде пользователя после PASS проверены 4/4 артефакта и 8/8 задач.
`openspec validate add-main-entity --strict` (0). В main specs добавлены
четыре требования cosmetics, в web-shell обновлён сценарий входа.
Содержимое обеих дельт сверено с результатом синхронизации.
`openspec validate --specs --strict` (0, 6/6). Перенесён весь change в
`openspec/changes/archive/2026-12-23-add-main-entity` вместе с .openspec.yaml.
`openspec validate --all --strict` до и после переноса (0, 6/6),
`openspec list --json` (0, активных изменений нет). Git передан router.

## Backend

### Проход 1 — 2026-12-23

В services/backend добавлены миграция 003_cosmetics, модели, две сущности
и раздельные репозитории средств и колонок с протоколами. Значения хранятся
по паре UUID, составные внешние ключи учитывают рабочее пространство.
В core/services операции распределены по четырём сервисам из design.md.
В api/cosmetics.py подключены 11 операций, в depends их зависимости.
Обновлены README, инструкции backend и smoke, «Не выпущено», тесты
test_http_contract.py и test_cosmetics.py. Раздел 2 tasks.md отмечен
по отчёту исполнителя UI и результатам общих проверок.

OpenSpec list/status/instructions apply (0), корень /srv/PanLab, spec-driven.
Локально в services/backend и затем из корня make format, make lint,
make test и в services/backend uv run basedpyright (все 0).
52 теста сервера, 99,13% src, 22 теста клиента. make be (0) применил
003_cosmetics. Проверены опубликованный адрес, схема и 101 запрос на
контейнере 66920d480ee6 (все статусы ожидаемые). По отчёту UI 10/10 e2e
и отдельная проверка исчезновения подсказки при расширении окна успешны.

В WSL использована свежая сессия того же пользователя с группой docker.
У стандартного host-gateway нет доступа к опубликованному порту PostgreSQL.
Для обеих команд Make через DC_BE/DC_FE и дополнительный Compose-файл
из stdin указано extra_hosts с host.docker.internal:172.19.0.1 (доступный
шлюз сети panlab-backend_default). make fe сначала вернул 2, отсутствует
мост docker0. Попытка отключить сеть для всей сборки остановлена, так как
установщику пакетов нужна сеть. Успешный make fe (0) использует тот же
Dockerfile через dockerfile_inline с отключённой сетью только для
`RUN --network=none pnpm run build`. Контейнер b72ba06be09b на образе
d0072819c803 healthy, порт 8810. Файлы Makefile, Dockerfile и Compose
не менялись. При пересоздании на этом стенде нужны те же временные параметры.

### Проход 2 — 2026-12-23, 18:04 МСК

С planner уточнены границы чисел и длина ключа. Введена проверка безопасных
целых для JavaScript и конечности binary64, включая переполнение при
преобразовании целого в дробное. Обновлены тесты и документация.
Повторены из корня make format, make lint, make test, из services/backend
uv run basedpyright (все 0). 52 теста сервера, 99,14% src, 22 теста клиента,
0 ошибок, предупреждений и замечаний basedpyright. git diff --check (0).
SHA256 задач 006/007 и обоих Makefile совпадают с исходными.

Повторный make be (0) с той же привязкой шлюза. Docker Compose port
backend-service 8000 → 0.0.0.0:8809. Docker inspect подтвердил соответствие
образу latest. Контейнер
`1fcd2c9bb61fa00524fa7210887e8dd754ecec565553a6813b42c4a193c72893`,
образ `sha256:5b95eb0177418b380119a0605074dce1f386923539e055671a9cc26b9170fff3`.
В контейнере uv run --no-sync alembic current и heads (0), 003_cosmetics (head).
Консоль Node, fetch к http://127.0.0.1:8809 (0). 35 HTTP 200, 44 HTTP 204
без тела, 18 ожидаемых HTTP 400, 7 ожидаемых HTTP 401, ошибки только со
строковым detail. Проверены health, OpenAPI (32 операции), профиль, смена
пароля и сессий, операции базы знаний, все 11 операций косметики, 7 типов,
коллизии, переименование, отказ по старому ключу, неверным числам и датам,
длинному ключу, смене типа, правке запрещённых и чужих данных. Проверены
неизменность после отказа, порядок, закрепление и удаление тестовых данных.
Тестовые учётные записи остаются на стенде.

Из services/frontend с LD_LIBRARY_PATH из секции Backend UI повторно
выполнена pnpm test:e2e cosmetics.spec.ts --reporter=line (0, 2/2).
Итоговые docker inspect и curl -fsS http://127.0.0.1:8809/health (0) —
true healthy, HTTP 200 `{"status":"ok"}`. Передача router для независимого gate.

### Проход 3 — 2026-12-23, 18:17 МСК

Перед передачей на финализацию повторно выполнен make be (0) с привязкой
host.docker.internal к 172.19.0.1 через DC_BE и дополнительную конфигурацию
Compose из stdin. Сборка оставила прежний контейнер, поэтому выполнен
docker compose up -d --force-recreate --no-deps --wait backend-service (0)
с той же привязкой. Docker inspect подтвердил соответствие образу latest.
Контейнер `05b7d3aea633a32dd0176bddc3de79044963c545d708f090c849bd4350eb33bf`,
образ `sha256:58443e6b59a9206dd2e4efbceae5f03523ccd73e6a25f8357e33937bf425101f`.
Compose port backend-service 8000 → 0.0.0.0:8809. В контейнере команды
uv run --no-sync alembic current и heads (0) показали 003_cosmetics (head).

Повторный smoke из консоли Node (0) на http://127.0.0.1:8809 по сценарию
прохода 2 дал 35 ответов 200, 44 ответа 204 без тела, 18 ожидаемых 400
и 7 ожидаемых 401 только со строковым detail. В services/frontend
pnpm test:e2e --reporter=line с указанным в разделе Backend UI LD_LIBRARY_PATH
прошёл с кодом 0, все 10 сценариев Chromium на компьютере и в мобильной
эмуляции. Тестовые учётные записи остались на стенде. Итоговый docker inspect
показал true healthy. Повторный curl -fsS http://127.0.0.1:8809/health
вернул HTTP 200 `{"status":"ok"}`. Контейнер оставлен запущенным.

## Backend UI

### Проход 1 — 2026-12-23

Клиент в services/frontend. Экран и операции в src/features/cosmetics,
контракт и таблица в src/types/table.ts и src/ui/table, форматтер в src/lib.
В src/api/client.ts добавлен DELETE. Обновлены docs/instructions/frontend.md
и проверка стартовой страницы e2e/account.spec.ts. В e2e/cosmetics.spec.ts
добавлены сценарии для компьютера и телефона. Настройки и редакторы используют
React Hook Form, даты и время выбираются в нативных полях в Popover.

Локальные pnpm lint, pnpm test (22 теста), pnpm build завершились с кодом 0.
Vite предупредил о размере пакетов index и Markdown свыше 500 КБ.
Пункты 2.1–2.3 переданы интегратору. Браузерные проверки ожидают
пересборки обоих контейнеров.

### Проход 2 — 2026-12-23

После сигнала интегратора об обновлении обоих контейнеров проверен
http://127.0.0.1:8810. Первый запуск Playwright (1) не открыл Chromium
из-за отсутствия libnspr4.so в системном пути. С библиотеками из кэша
`LD_LIBRARY_PATH=$HOME/.cache/panlab-playwright-deps/usr/lib/x86_64-linux-gnu`
команды `pnpm test:e2e cosmetics.spec.ts --reporter=line` (0, 2/2)
и `pnpm test:e2e --reporter=line` (0, 10/10) прошли в Chromium для
desktop и mobile. Проверены коллизии, смена ключа, защита типа, все семь
редакторов, закрепление, перетаскивание на компьютере, отмена и подтверждение
удаления, преобразования UTC+3 на границе года. В консоли Node с Playwright
проверены полная подсказка и редактор при ширине 375 px, исчезновение подсказки
после расширения до 1440 px (0). Исправлений после сборки не потребовалось.
Результат передан интегратору и router.

## Quality_gate

### Проход 1 — 2026-12-23, 18:07 МСК

PASS. Независимо проверены задача, обе дельты, код, тесты, README,
инструкции и запись «Не выпущено». HEAD и четыре исходные SHA256 совпадают.
git diff --check и openspec validate add-main-entity --strict завершены с 0.
Проверены границы слоёв, DI по ресурсам, миграция, модель доступа, объявления
Field и docstring, описания новых публичных схем в OpenAPI. Нарушений
контракта в проверенных сценариях не обнаружено.

По отчёту исполнителя выполнены make format и повторный make be.
Независимые uv run ruff check ., uv run ruff format --check .,
sh scripts/check-format-excludes.sh, make lint, make test и uv run
basedpyright прошли с 0. Изолированные тесты сервера 52/52, покрытие
всего src 99,14%, клиент 22/22, basedpyright без замечаний.

Из свежей сессии WSL PanLab того же пользователя проверены docker ps,
docker inspect и docker image inspect. Контейнер 1fcd2c9bb61f создан
18:03:29 МСК, образ совпал с panlab-backend:latest (5b95eb017741).
В контейнере uv run --no-sync alembic current (0) показал 003_cosmetics
(head). Через опубликованный порт 127.0.0.1:8809 выполнены 71 запрос из
консоли Node (0). Проверены 32 операции OpenAPI и все 11 операций
косметики в реальной среде, семь типов, переименование, коллизии, порядок,
закрепление, изоляция данных и запрет изменения типа. Удалены тестовые
строки и колонки консольной проверки. Получены ожидаемые 33 ответа 200,
31 ответ 204 без тела, 6 ответов 400 и 1 ответ 401 только со строковым detail.

На порту 8810 pnpm test:e2e --reporter=line с LD_LIBRARY_PATH из отчёта UI
прошёл с 0 (10/10, Chromium desktop и мобильная эмуляция). Дополнительно
в консоли через @playwright/test проверены исчезновение подсказки при
расширении с 375 до 1440 px и сохранение черновика после смены ключа
в другой сессии редактирования, обновления таблицы и повтора записи (0).
Тестовые учётные записи остаются на стенде. Итоговый docker inspect
показал true healthy, curl /health вернул HTTP 200 и {"status":"ok"}.
Контейнер запущен. Архивация, коммиты, релиз и закрытие не выполнялись.
