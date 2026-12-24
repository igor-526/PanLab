---
name: backend
description: Архитектурные правила backend PanLab - слои, импорты, именование, DI, БД, тесты. Использовать при изменении services/backend; профильные файлы рядом читаются по таблице.
---

# Правила backend

Единственный источник архитектурных правил backend. Роли `backend`, `mcp`
(структура слоёв сервиса) и `quality_gate` ссылаются сюда и не копируют текст.

## Что читать

| Условие | Файл |
|---|---|
| Всегда при правках backend | этот файл |
| Маршруты, ошибки, коды ответов, OpenAPI | [http-contract.md](http-contract.md) |
| Изменения `core/entities` или `core/schemas` | [pydantic.md](pydantic.md) |
| Проверки, сборка, smoke, профили | [checks.md](checks.md) |
| Миграции, модели, сидирование | раздел «БД» ниже |
| UI | [frontend skill](../frontend/SKILL.md) |
| Формулы | [formulas skill](../formulas/SKILL.md) |
| Запуск, настройки, API ресурсов | [docs/instructions/backend.md](../../../docs/instructions/backend.md) (читайте нужный раздел из оглавления) |

## Слои

- Бизнес-логика только в `core/services`. Entity содержит данные и доменную
  валидацию, ошибки наружу идут через сервис.
- `api` — тонкие маршруты: `Depends` и вызов сервиса, без бизнес-ветвлений
  и локального перехвата доменных ошибок. `depends` собирает зависимости,
  `utils` содержит инфраструктурные адаптеры (БД, базовые хелперы SQLAlchemy).
- Методы, сущности, протоколы, репозитории и DTO разделяются по ресурсу.
  Профильный сервис внедряется в маршрут напрямую, без общего фасада, смешанного
  сервиса и дублирующего модуля функций. Зависимость одной операции не входит
  в сборку остальных маршрутов.
- DTO лежат в `core/schemas/api/<resource>.py` и реэкспортируются через
  `core/schemas/api/__init__.py`. Новый тип вводят, только если не хватает
  существующих типов и скаляров. Внутренние проекции — в
  `core/schemas/projections/`, отдельно от `api/` и Entity, наследуются от
  `BaseSchema`, импортируются из `core.schemas`.
- Базовые сущности и миксины (`Entity`, `TimeStampMixin`, `SoftDeleteMixin`) —
  из `core.entities`. Используйте PEP 695 generic-синтаксис (`class Foo[E: Entity]`).
- Лишний класс исключения только ради текста запрещён: проверяйте новые
  исключения и обработчики, не дублируйте `ClientError` без отдельной семантики.
- Настройки — только в `settings.py` (`pydantic-settings`).

## Импорты

- Публичные API-схемы — только `from core.schemas.api import ...`, сервисы —
  только `from core.services import ...`, таблицы и хелперы — только
  `from models import ...`. Импорт `from <пакет>.<модуль> import ...` снаружи
  пакета запрещён, внутри пакета используйте относительные импорты.
- API-схемы наследуются от `core.schemas.baseschema.BaseSchema`, без бизнес-правил.
- Новые таблицы импортируйте в `models/__init__.py` и покрывайте миграцией Alembic.
- Сервисы зависят только от `core.protocols…`, без `from repositories…`, без
  `.session` и `.commit()`.

## Именование

- Классы протоколов оканчиваются на `Protocol`, сервисов — на `Service`.
  Файлы протоколов — `_protocol.py`, сервисов — `_service.py` (кроме `__init__.py`).
- Файлы репозиториев — с суффиксом `_repository` (кроме `abstract_repository.py`).

## DI и сессия

- У каждого репозитория есть `Protocol` в `core/protocols/repositories/`, DI
  отдаёт протокол, репозиторий получает `AsyncSession` в конструкторе.
- Репозиторий не владеет сессией: не создаёт `async_sessionmaker` и не
  выполняет commit/rollback чужой сессии. Для HTTP есть `utils.database.get_session`,
  для сидирования границу задаёт `run_seeding`.
- Одна сессия на запрос: все фабрики в `depends/repositories.py` принимают
  `Depends(get_session, scope="function")` (`commit` до отправки ответа, одинаковый
  scope иначе даёт две сессии). Отдельный `SessionFactory()` в `depends/` запрещён.
- `depends/services.py` — только фабрики сервисов, `depends/repositories.py` —
  только фабрики репозиториев. DI-фабрики утилит и инфраструктурных адаптеров
  — в `depends/utils.py`, их протоколы — в пакете `core/protocols/utils/`
  (модули `*_protocol.py`, реэкспорт через `__init__.py`). Снаружи пакета импорт
  только `from core.protocols.utils import ...`, внутри — относительные.
- В эндпоинтах не заводят модульные алиасы `X = Annotated[..., Depends(...)]`,
  зависимость пишут прямо в параметре.
- `@asynccontextmanager` и generator-зависимости аннотируются `AsyncGenerator`,
  не `AsyncIterator`.
- В `.docker-compose/docker-compose.backend.yml` нет секции `environment:`,
  переменные описаны в `services/backend/.env` и `.env.example` и приходят через `env_file`.

## API

- Изменяющие маршруты — только `POST` и `DELETE`, `PUT`/`PATCH` не используются.
- Пути строят по индексированному UUID (`<resource>_id`), не по имени или slug.
- Коды и формат ошибок — в [http-contract.md](http-contract.md).

## БД

- Строковые колонки — `String(length)`, не `Text`. Enum — `StrEnum` в Entity и
  `String(len(max_member))` в таблице, без доменных `CheckConstraint` в metadata.
- Прикладной SQL остаётся в репозитории, без helper-модулей `_queries`.
- Сидирование и его SQL — в пакете `seeds` (SQL в `seeds/storage.py`), репозитории
  для него не создают.

## Окружение

- В Docker команды запускают через `uv run --no-sync`.
- Версия Python задана в `services/backend/.python-version` и `pyproject.toml`.
- Unit-тесты изолированы от сети, локальных `.env` и внешней БД. Тесты с
  реальными сервисами помечают `@pytest.mark.infrastructure`.
