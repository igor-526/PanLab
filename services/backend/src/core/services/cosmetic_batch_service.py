import asyncio
import re
from typing import Any
from uuid import UUID

from pydantic import TypeAdapter, ValidationError

from core.entities import CellValue, ColumnType
from core.exceptions import ClientError
from core.protocols.utils import TransactionProtocol
from core.schemas.api import (
    BatchOperation,
    BatchOperationResult,
    BatchOptionsResult,
    BatchResult,
    BatchSample,
    ClearCellsWhere,
    CreateColumns,
    CreateRows,
    DeleteColumns,
    DeleteRows,
    DeleteRowsWhere,
    DestructiveOperation,
    DictionaryOptionOutput,
    FilterSpec,
    IntegrationColumnCreate,
    IntegrationColumnUpdate,
    IntegrationFormulaColumn,
    Pagination,
    PinColumns,
    RenameRows,
    ReorderColumns,
    SafeOperation,
    SetCells,
    SetCellsWhere,
    SetOptions,
    TableQuery,
    UpdateColumns,
    UpdateFormulas,
)
from core.schemas.api.integration_batch import MAX_BATCH_CELLS, MAX_BATCH_OPTIONS, MAX_BATCH_ROWS

from .cosmetic_cell_service import CosmeticCellService
from .cosmetic_column_service import CosmeticColumnService
from .cosmetic_service import CosmeticService
from .cosmetic_table_service import CosmeticTableService
from .integration_column_service import IntegrationColumnService
from .integration_formula_service import IntegrationFormulaService

SAMPLES = 5
PAGE = 100
_SAFE = TypeAdapter(SafeOperation)
_DESTRUCTIVE = TypeAdapter(DestructiveOperation)
_OPTION_REF = re.compile(r"^@([A-Za-z0-9_]{1,32})\.(.+)$")


class CosmeticBatchService:
    """Пакет операций над таблицей: одна транзакция, делегирование сервисам одиночных операций."""

    def __init__(
        self,
        transaction: TransactionProtocol,
        rows: CosmeticService,
        cells: CosmeticCellService,
        columns: CosmeticColumnService,
        editor: IntegrationColumnService,
        formulas: IntegrationFormulaService,
        table: CosmeticTableService,
        timeout: float,
    ) -> None:
        self._transaction = transaction
        self._rows = rows
        self._cells = cells
        self._columns = columns
        self._editor = editor
        self._formulas = formulas
        self._table = table
        self._timeout = timeout

    @staticmethod
    def _parse(raw: list[dict[str, Any]], destructive: bool) -> list[BatchOperation]:
        adapter = _DESTRUCTIVE if destructive else _SAFE
        operations: list[BatchOperation] = []
        for index, item in enumerate(raw):
            try:
                operations.append(adapter.validate_python(item))
            except ValidationError as error:
                first = error.errors()[0]
                place = ".".join(str(part) for part in first["loc"][1:] or first["loc"])
                kind = "удаляющей" if not destructive else "неразрушающей"
                hint = f" Операция относится к {kind} группе" if first["type"] == "union_tag_invalid" else ""
                raise ClientError(f"Операция #{index}: поле {place}: {first['msg']}.{hint}") from None
        return operations

    async def run(
        self, workspace: UUID, raw: list[dict[str, Any]], dry_run: bool, *, destructive: bool
    ) -> BatchResult:
        operations = self._parse(raw, destructive)
        self._check_limits(operations)
        savepoint = await self._transaction.savepoint()
        aliases: dict[str, UUID] = {}
        results: list[BatchOperationResult] = []
        try:
            async with asyncio.timeout(self._timeout):
                await self._columns.lock_schema(workspace)
                for index, operation in enumerate(operations):
                    try:
                        results.append(await self._apply(workspace, index, operation, aliases, dry_run))
                    except ClientError as error:
                        raise ClientError(f"Операция #{index} ({operation.op}): {error.detail}") from error
        except TimeoutError as error:
            raise ClientError("Пакет превысил лимит времени, данные не изменены") from error
        except BaseException:
            await savepoint.rollback()
            raise
        if dry_run:
            await savepoint.rollback()
        else:
            await savepoint.commit()
        return BatchResult(dry_run=dry_run, results=results)

    @staticmethod
    def _check_limits(operations: list[BatchOperation]) -> None:
        rows = cells = options = 0
        for operation in operations:
            if isinstance(operation, CreateRows):
                rows += len(operation.rows)
                cells += sum(len(row.cells) for row in operation.rows)
            elif isinstance(operation, SetCells):
                cells += len(operation.cells)
            elif isinstance(operation, SetOptions):
                options += sum(len(item.options) for item in operation.columns)
            elif isinstance(operation, CreateColumns):
                options += sum(len(item.options or []) for item in operation.columns)
        for name, value, limit in (
            ("строк", rows, MAX_BATCH_ROWS),
            ("ячеек", cells, MAX_BATCH_CELLS),
            ("вариантов справочника", options, MAX_BATCH_OPTIONS),
        ):
            if value > limit:
                raise ClientError(f"В пакете {value} {name}, лимит {limit}. Разделите пакет")

    @staticmethod
    def _define(aliases: dict[str, UUID], alias: str | None, uuid: UUID) -> None:
        if alias is None:
            return
        if alias in aliases:
            raise ClientError(f"Псевдоним @{alias} уже занят")
        aliases[alias] = uuid

    @classmethod
    def _expression(cls, aliases: dict[str, UUID], expression: str) -> str:
        """Заменяет col_id("@псевдоним") на UUID колонки, созданной ранее в пакете."""

        def replace(match: re.Match[str]) -> str:
            return f'col_id("{cls._uuid(aliases, "@" + match[1])}")'

        return re.sub(r'col_id\("@([A-Za-z0-9_]{1,32})"\)', replace, expression)

    @staticmethod
    def _uuid(aliases: dict[str, UUID], ref: str) -> UUID:
        if ref.startswith("@"):
            found = aliases.get(ref[1:])
            if found is None:
                raise ClientError(f"Псевдоним {ref} не определён ранее в пакете")
            return found
        try:
            return UUID(ref)
        except ValueError as error:
            raise ClientError(f"Некорректный UUID «{ref}»") from error

    async def _value(self, workspace: UUID, aliases: dict[str, UUID], column: UUID, value: CellValue) -> CellValue:
        """Заменяет @псевдоним.Название на UUID варианта справочника."""
        if not isinstance(value, list):
            return value
        result: list[str] = []
        for item in value:
            match = _OPTION_REF.match(item)
            if match is None:
                result.append(item)
                continue
            if aliases.get(match[1]) != column:
                raise ClientError(f"Ссылка {item} должна указывать на колонку этой ячейки")
            current, _ = await self._editor.find(workspace, column)
            found = [o.uuid for o in current.options or [] if o.label == match[2]]
            if not found:
                raise ClientError(f"Вариант «{match[2]}» не найден")
            result.append(str(found[0]))
        return result

    async def _write(
        self, workspace: UUID, aliases: dict[str, UUID], row: UUID, column: UUID, value: CellValue
    ) -> None:
        await self._cells.write(workspace, row, column, await self._value(workspace, aliases, column, value))

    async def _select(self, workspace: UUID, spec: FilterSpec) -> tuple[list[UUID], list[BatchSample]]:
        if not spec.groups:
            raise ClientError("Фильтр не должен быть пустым")
        found: list[UUID] = []
        samples: list[BatchSample] = []
        offset = 0
        while True:
            query = TableQuery(filter=spec, pagination=Pagination(limit=PAGE, offset=offset))
            page = await self._table.table(workspace, query)
            for row in page.rows:
                found.append(row.uuid)
                if len(samples) < SAMPLES:
                    name = row.values.get("name")
                    samples.append(BatchSample(uuid=row.uuid, name=name if isinstance(name, str) else ""))
            offset += PAGE
            if offset >= page.total:
                return found, samples

    @staticmethod
    def _expect(rows: int, expected: int | None, dry_run: bool) -> None:
        if dry_run:
            return
        if expected is None:
            raise ClientError("Передайте expected_affected, равный affected из предпросмотра (dry_run)")
        if expected != rows:
            raise ClientError(f"Затронуто {rows} строк, ожидалось {expected}")

    async def _samples(self, workspace: UUID, rows: list[UUID]) -> list[BatchSample]:
        result = []
        for row in rows[:SAMPLES]:
            table = await self._table.row(workspace, row)
            name = table.rows[0].values.get("name")
            result.append(BatchSample(uuid=row, name=name if isinstance(name, str) else ""))
        return result

    async def _apply(
        self, workspace: UUID, index: int, operation: BatchOperation, aliases: dict[str, UUID], dry_run: bool
    ) -> BatchOperationResult:
        result = BatchOperationResult(index=index, op=operation.op)
        match operation:
            case CreateColumns():
                for spec in operation.columns:
                    if spec.expression is not None:
                        formula = IntegrationFormulaColumn(
                            title=spec.title,
                            type=spec.type,
                            expression=self._expression(aliases, spec.expression),
                            fill=spec.fill,
                            hint=spec.hint,
                        )
                        created = await self._formulas.create(workspace, formula)
                    else:
                        created = await self._editor.create(
                            workspace,
                            IntegrationColumnCreate(
                                title=spec.title,
                                type=spec.type,
                                editable=spec.editable,
                                multiple=spec.multiple,
                                options=spec.options,
                                fill=spec.fill,
                                hint=spec.hint,
                            ),
                        )
                    self._define(aliases, spec.alias, created)
                    result.created.append(created)
                    if spec.type == ColumnType.DICTIONARY and spec.expression is None:
                        current, _ = await self._editor.find(workspace, created)
                        result.options.append(self._options(created, current.options))
            case UpdateColumns():
                for update in operation.columns:
                    changes = IntegrationColumnUpdate.model_validate(
                        update.model_dump(exclude={"column"}, exclude_unset=True)
                    )
                    await self._editor.update(workspace, self._uuid(aliases, update.column), changes)
            case PinColumns():
                for pin in operation.columns:
                    await self._columns.pin(workspace, self._uuid(aliases, pin.column), pin.pinned)
            case ReorderColumns():
                await self._columns.reorder(workspace, [self._uuid(aliases, ref) for ref in operation.columns])
            case SetOptions():
                for opt in operation.columns:
                    column = self._uuid(aliases, opt.column)
                    updated = await self._editor.set_options(workspace, column, opt.options)
                    result.options.append(BatchOptionsResult(column=column, options=updated.options))
            case UpdateFormulas():
                for form in operation.formulas:
                    column = self._uuid(aliases, form.column)
                    revision = form.revision
                    if revision is None:
                        current, _ = await self._editor.find(workspace, column)
                        revision = current.formula_revision or 0
                    await self._formulas.update(
                        workspace, column, self._expression(aliases, form.expression), revision
                    )
            case CreateRows():
                for new_row in operation.rows:
                    row = await self._rows.create(workspace, new_row.name)
                    self._define(aliases, new_row.alias, row)
                    result.created.append(row)
                    for key, value in new_row.cells.items():
                        await self._write(workspace, aliases, row, self._uuid(aliases, key), value)
            case RenameRows():
                for rename in operation.rows:
                    await self._rows.rename(workspace, self._uuid(aliases, rename.row), rename.name)
            case SetCells():
                for cell in operation.cells:
                    row, column = self._uuid(aliases, cell.row), self._uuid(aliases, cell.column)
                    await self._write(workspace, aliases, row, column, cell.value)
            case SetCellsWhere() | ClearCellsWhere():
                found, result.samples = await self._select(workspace, operation.filter)
                result.affected = len(found)
                self._expect(len(found), operation.expected_affected, dry_run)
                column = self._uuid(aliases, operation.column)
                value = operation.value if isinstance(operation, SetCellsWhere) else None
                for row in found:
                    await self._write(workspace, aliases, row, column, value)
            case DeleteRowsWhere():
                found, result.samples = await self._select(workspace, operation.filter)
                result.affected = len(found)
                self._expect(len(found), operation.expected_affected, dry_run)
                for row in found:
                    await self._rows.delete(workspace, row)
            case DeleteRows():
                found = [self._uuid(aliases, ref) for ref in operation.rows]
                result.affected = len(found)
                result.samples = await self._samples(workspace, found)
                self._expect(len(found), operation.expected_affected, dry_run)
                for row in found:
                    await self._rows.delete(workspace, row)
            case DeleteColumns():
                for ref in operation.columns:
                    await self._columns.delete(workspace, self._uuid(aliases, ref))
        return result

    @staticmethod
    def _options(column: UUID, options: list | None) -> BatchOptionsResult:
        return BatchOptionsResult(
            column=column, options=[DictionaryOptionOutput(uuid=o.uuid, label=o.label) for o in options or []]
        )
