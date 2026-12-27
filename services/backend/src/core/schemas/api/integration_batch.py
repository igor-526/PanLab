from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import ConfigDict, Field, StrictBool, StrictInt

from core.entities import CellValue, ColumnType
from core.schemas.baseschema import BaseSchema

from .cosmetic_column import DictionaryOptionInput, DictionaryOptionOutput
from .integration_cosmetic import IntegrationRow
from .table_query import FilterSpec

MAX_BATCH_OPERATIONS = 50
MAX_BATCH_ROWS = 250
MAX_BATCH_CELLS = 3000
MAX_BATCH_COLUMNS = 50
MAX_BATCH_OPTIONS = 500
MAX_ROWS_BY_ID = 100

type Ref = Annotated[
    str,
    Field(description="UUID либо ссылка @псевдоним на колонку или строку, созданную ранее в этом пакете"),
]


class BatchColumn(BaseSchema):
    """Новая колонка пакета: ручная или формульная, если задано expression."""

    model_config = ConfigDict(extra="forbid")
    title: str = Field(default=..., description="Название колонки")
    type: ColumnType = Field(default=..., description="Тип значения, у формулы тип результата")
    expression: str | None = Field(default=None, description="Выражение формулы, null для ручной колонки")
    editable: StrictBool = Field(default=True, description="Значения можно редактировать")
    multiple: StrictBool | None = Field(default=None, description="Множественный выбор, только для справочника")
    options: list[DictionaryOptionInput] | None = Field(default=None, description="Варианты нового справочника")
    fill: str | None = Field(default=None, description="Цвет фона #RRGGBB или null")
    hint: str = Field(default="", description="Подсказка заголовка")
    alias: str | None = Field(
        default=None, alias="as", pattern=r"^[A-Za-z0-9_]{1,32}$", description="Псевдоним для ссылок @псевдоним"
    )


class BatchColumnUpdate(BaseSchema):
    """Частичное изменение колонки, незаданные поля остаются прежними."""

    model_config = ConfigDict(extra="forbid")
    column: Ref
    title: str | None = Field(default=None, description="Новое название колонки")
    editable: StrictBool | None = Field(default=None, description="Значения можно редактировать")
    multiple: StrictBool | None = Field(default=None, description="Множественный выбор справочника")
    fill: str | None = Field(default=None, description="Цвет фона #RRGGBB, явный null снимает заливку")
    hint: str | None = Field(default=None, description="Подсказка заголовка")


class BatchPin(BaseSchema):
    """Закрепление или снятие закрепления колонки."""

    model_config = ConfigDict(extra="forbid")
    column: Ref
    pinned: StrictBool = Field(default=..., description="true закрепляет, false снимает")


class BatchOptions(BaseSchema):
    """Полный список вариантов справочника колонки."""

    model_config = ConfigDict(extra="forbid")
    column: Ref
    options: list[DictionaryOptionInput] = Field(default=..., description="Варианты с UUID или новые без UUID")


class BatchFormula(BaseSchema):
    """Новое выражение формульной колонки."""

    model_config = ConfigDict(extra="forbid")
    column: Ref
    expression: str = Field(default=..., description="Новый текст выражения")
    revision: StrictInt | None = Field(default=None, description="Ожидаемая ревизия, null берёт текущую")


class BatchRow(BaseSchema):
    """Новая строка со значениями ячеек."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(default=..., description="Наименование от 1 до 255 символов")
    cells: dict[str, CellValue] = Field(
        default_factory=dict,
        description="Значения по колонкам. Ключ UUID или @псевдоним. Вариант справочника UUID или @псевдоним.Название",
    )
    alias: str | None = Field(
        default=None, alias="as", pattern=r"^[A-Za-z0-9_]{1,32}$", description="Псевдоним для ссылок @псевдоним"
    )


class BatchRename(BaseSchema):
    """Новое наименование строки."""

    model_config = ConfigDict(extra="forbid")
    row: Ref
    name: str = Field(default=..., description="Наименование от 1 до 255 символов")


class BatchCell(BaseSchema):
    """Значение одной ячейки."""

    model_config = ConfigDict(extra="forbid")
    row: Ref
    column: Ref
    value: CellValue = Field(default=..., description="Значение по типу колонки, null очищает ячейку")


class CreateColumns(BaseSchema):
    """Создать колонки по порядку."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["create_columns"]
    columns: list[BatchColumn] = Field(default=..., min_length=1, max_length=MAX_BATCH_COLUMNS)


class UpdateColumns(BaseSchema):
    """Изменить свойства колонок."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["update_columns"]
    columns: list[BatchColumnUpdate] = Field(default=..., min_length=1, max_length=MAX_BATCH_COLUMNS)


class PinColumns(BaseSchema):
    """Закрепить или открепить колонки."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["pin_columns"]
    columns: list[BatchPin] = Field(default=..., min_length=1, max_length=MAX_BATCH_COLUMNS)


class ReorderColumns(BaseSchema):
    """Задать порядок всех дополнительных колонок."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["reorder_columns"]
    columns: list[Ref] = Field(default=..., min_length=1, max_length=MAX_BATCH_COLUMNS)


class SetOptions(BaseSchema):
    """Задать варианты нескольких справочников."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["set_options"]
    columns: list[BatchOptions] = Field(default=..., min_length=1, max_length=MAX_BATCH_COLUMNS)


class UpdateFormulas(BaseSchema):
    """Обновить выражения нескольких формульных колонок."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["update_formulas"]
    formulas: list[BatchFormula] = Field(default=..., min_length=1, max_length=MAX_BATCH_COLUMNS)


class CreateRows(BaseSchema):
    """Создать строки со значениями ячеек."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["create_rows"]
    rows: list[BatchRow] = Field(default=..., min_length=1, max_length=MAX_BATCH_ROWS)


class RenameRows(BaseSchema):
    """Переименовать строки."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["rename_rows"]
    rows: list[BatchRename] = Field(default=..., min_length=1, max_length=MAX_BATCH_ROWS)


class SetCells(BaseSchema):
    """Записать ячейки разных строк и колонок."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["set_cells"]
    cells: list[BatchCell] = Field(default=..., min_length=1, max_length=MAX_BATCH_CELLS)


class SetCellsWhere(BaseSchema):
    """Записать одно значение в колонку у всех строк, прошедших фильтр."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["set_cells_where"]
    filter: FilterSpec = Field(default=..., description="Фильтр строк, как в запросе таблицы")
    column: Ref
    value: CellValue = Field(default=..., description="Значение по типу колонки")
    expected_affected: StrictInt | None = Field(
        default=None, ge=0, description="Число строк из предпросмотра, обязательно без dry_run"
    )


class DeleteRows(BaseSchema):
    """Удалить строки по списку."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["delete_rows"]
    rows: list[Ref] = Field(default=..., min_length=1, max_length=MAX_BATCH_ROWS)
    expected_affected: StrictInt | None = Field(
        default=None, ge=0, description="Число строк из предпросмотра, обязательно без dry_run"
    )


class DeleteRowsWhere(BaseSchema):
    """Удалить все строки, прошедшие фильтр."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["delete_rows_where"]
    filter: FilterSpec = Field(default=..., description="Фильтр строк, как в запросе таблицы")
    expected_affected: StrictInt | None = Field(
        default=None, ge=0, description="Число строк из предпросмотра, обязательно без dry_run"
    )


class ClearCellsWhere(BaseSchema):
    """Очистить колонку у всех строк, прошедших фильтр."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["clear_cells_where"]
    filter: FilterSpec = Field(default=..., description="Фильтр строк, как в запросе таблицы")
    column: Ref
    expected_affected: StrictInt | None = Field(
        default=None, ge=0, description="Число строк из предпросмотра, обязательно без dry_run"
    )


class DeleteColumns(BaseSchema):
    """Удалить колонки со всеми значениями."""

    model_config = ConfigDict(extra="forbid")
    op: Literal["delete_columns"]
    columns: list[Ref] = Field(default=..., min_length=1, max_length=MAX_BATCH_COLUMNS)


type SafeOperation = Annotated[
    CreateColumns
    | UpdateColumns
    | PinColumns
    | ReorderColumns
    | SetOptions
    | UpdateFormulas
    | CreateRows
    | RenameRows
    | SetCells
    | SetCellsWhere,
    Field(discriminator="op"),
]
type DestructiveOperation = Annotated[
    DeleteRows | DeleteRowsWhere | ClearCellsWhere | DeleteColumns, Field(discriminator="op")
]
type BatchOperation = SafeOperation | DestructiveOperation


class BatchRequest(BaseSchema):
    """Пакет операций, выполняется атомарно по порядку. Формат операций проверяет сервис с индексом операции."""

    model_config = ConfigDict(extra="forbid")
    operations: list[dict[str, Any]] = Field(
        default=..., min_length=1, max_length=MAX_BATCH_OPERATIONS, description="Операции по порядку, поле op"
    )
    dry_run: StrictBool = Field(default=False, description="Выполнить и откатить, данные не меняются")


class BatchSample(BaseSchema):
    """Пример затронутой строки."""

    uuid: UUID = Field(default=..., description="Идентификатор строки")
    name: str = Field(default=..., description="Наименование строки")


class BatchOptionsResult(BaseSchema):
    """Варианты справочника после операции."""

    column: UUID = Field(default=..., description="UUID колонки")
    options: list[DictionaryOptionOutput] = Field(default=..., description="Варианты с UUID")


class BatchOperationResult(BaseSchema):
    """Результат одной операции пакета."""

    index: int = Field(default=..., description="Номер операции с нуля")
    op: str = Field(default=..., description="Тип операции")
    created: list[UUID] = Field(default_factory=list, description="UUID созданных колонок или строк по порядку")
    affected: int | None = Field(default=None, description="Число затронутых строк для операций по строкам")
    samples: list[BatchSample] = Field(default_factory=list, description="До 5 затронутых строк")
    options: list[BatchOptionsResult] = Field(default_factory=list, description="Варианты изменённых справочников")


class BatchResult(BaseSchema):
    """Итог пакета: результаты в порядке запроса."""

    dry_run: bool = Field(default=..., description="Пакет был откачен")
    results: list[BatchOperationResult] = Field(default=..., description="Результаты операций по порядку")


class IntegrationRowIds(BaseSchema):
    """Список строк для чтения."""

    model_config = ConfigDict(extra="forbid")
    rows: list[UUID] = Field(default=..., min_length=1, max_length=MAX_ROWS_BY_ID, description="UUID строк")
    column_uuids: list[UUID] | None = Field(
        default=None, description="UUID видимых колонок, null для всех, пустой список для наименования"
    )


class IntegrationRowList(BaseSchema):
    """Строки в порядке запроса."""

    rows: list[IntegrationRow] = Field(default=..., description="Строки в формате одной строки")
