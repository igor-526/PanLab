# Чеклист backend (FAIL без исключений)

Нормативный текст правил — [skill backend](../backend/SKILL.md). Здесь только
что проверять. Для каждого пункта gate сверяет определения, экспорты, импорты,
обработчики и тесты.

1. **Репозитории и протоколы.** Для каждого репозитория есть `Protocol` в
   `core/protocols/repositories/`, DI отдаёт протокол. Репозиторий не владеет
   `async_sessionmaker` и сессией. SQL сидирования в `seeds/storage.py`, прикладной SQL
   в репозитории, имена `_repository`.
2. **Сервисы.** Импортируют только `core.protocols…`, без `.session` и `.commit()`.
   Бизнес-логика только в `core/services`.
3. **API-слой.** Тонкие маршруты, нет бизнес-`if` и локального перехвата. Нет
   `PUT`/`PATCH`. Пути по UUID. Нет модульных алиасов `Annotated[..., Depends]`.
3a. **Границы сервисов и DI.** Свой сервис на ресурс. FAIL за смешанный сервис,
   общий фасад, дублирующий модуль функций, лишнюю зависимость маршрута и смешение
   Entity, репозиториев и протоколов разных ресурсов.
4. **API-схемы.** Из `core.schemas.api`, наследуют `BaseSchema`, без доменной
   валидации. FAIL за смешение DTO разных ресурсов.
4a. **Импорты сервисов и models.** Снаружи пакетов только `from core.services import`
   и `from models import`.
4c. **Проекции.** FAIL за лишние обёртки и проекцию вне `core/schemas/projections/`
   (в `api/` или Entity). Наследуют `BaseSchema`, импорт из `core.schemas`.
4d. **Исключения.** FAIL, если тип дублирует `ClientError` без отдельной
   обработки. Тестами проверены безопасный `detail` и проброс ошибок БД до middleware.
5. **Entity и схемы.** Проверить [описания Pydantic](../backend/pydantic.md),
   включая проекции. Указать класс или поле нарушения.
6. **Модели БД.** `String(length)`, enum как `StrEnum` + `String(len)`, нет
   доменных `CheckConstraint`, таблицы в `models/__init__.py` и в миграции.
7. **Async CM.** `AsyncGenerator`, не `AsyncIterator`.
8. **depends и утилиты.** Раскладка `depends/*` и `core/protocols/utils/`, нейминг
   протоколов и сервисов, нет `environment:` в compose backend.
9. **Одна сессия на запрос.** `Depends(get_session, scope="function")` во всех
   фабриках, нет `SessionFactory()` в `depends/`.
10. **HTTP-контракт и OpenAPI.** По [http-contract](../backend/http-contract.md):
    коды, строковый `detail` для невалидного JSON, валидации, неизвестных маршрутов,
    методов и сбоев БД, при любом DEBUG без traceback, редиректов и 422, единый
    формат в OpenAPI и ответе, секреты не попадают в логи.
11. **Frontend (при UI).** Границы модулей, общий транспорт, валидация ответа в
    сервисах, сценарии из [инструкции](../../../docs/instructions/frontend.md).
12. **Пересборка и smoke (QG-FULL и контейнерные правки).** `make be` выполнен после
    финальных правок, ID образа и контейнера совпадают. Независимо выполнен
    [smoke](../../../docs/instructions/smoke.md) через опубликованный порт, проверены
    миграции PostgreSQL, затронутые операции и `GET /health`. Контейнер оставлен
    запущенным. Старый образ и Uvicorn на хосте PASS не допускают.
13. **Статические проверки.** `make format`, `make lint`, `make test` (coverage ≥90%
    всего `src`) и basedpyright выполнены независимо.
