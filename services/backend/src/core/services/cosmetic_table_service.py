from collections.abc import Iterable, Mapping
from uuid import UUID

from core.entities import OPERATORS_BY_TYPE, CellValue, ColumnType, Cosmetic, CosmeticColumn
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol
from core.schemas.api import (
    ColumnStyle,
    CosmeticTable,
    FormulaAggregate,
    FormulaDependency,
    FormulaIssue,
    FormulaOutput,
    FormulaPreview,
    FormulaPreviewRequest,
    FormulaPreviewRow,
    TableColumn,
    TableQuery,
    TableRow,
    TableSelection,
    TableTotal,
)

from .cosmetic_column_service import CosmeticColumnService
from .filter_preset_service import FilterPresetService
from .formula_service import (
    MAX_AGGREGATE_ROWS,
    AggregateKey,
    AggregateResult,
    CompiledFormula,
    FormulaPlan,
    FormulaService,
    aggregate_type,
)
from .table_query_service import TableQueryService


class CosmeticTableService:
    def __init__(
        self, rows: CosmeticRepositoryProtocol, columns: CosmeticColumnRepositoryProtocol, presets: FilterPresetService
    ) -> None:
        self._rows = rows
        self._columns = columns
        self._presets = presets

    @staticmethod
    def _name() -> TableColumn:
        style = ColumnStyle(hint="", align="left", bold=False, italic=False, underline=False)
        return TableColumn(
            uuid=CosmeticColumnService.NAME_ID,
            title=CosmeticColumnService.NAME_TITLE,
            type=ColumnType.TEXT,
            key="name",
            header=style,
            cell=style,
            pinned=True,
            movable=False,
            configurable=False,
            editable=True,
            filterable=True,
            sortable=True,
            operators=OPERATORS_BY_TYPE[ColumnType.TEXT],
            fill=None,
        )

    @staticmethod
    def _evaluate(
        row: Cosmetic,
        formula: CompiledFormula,
        aggregates: Mapping[AggregateKey, AggregateResult] | None = None,
        known: Mapping[UUID, CellValue] | None = None,
        notes: Mapping[UUID, str] | None = None,
    ) -> tuple[CellValue, FormulaIssue | None]:
        values = {
            key: row.name if key == CosmeticColumnService.NAME_ID else row.values.get(key)
            for key in formula.references
        }
        values.update({key: value for key, value in (known or {}).items() if key in formula.references})
        value, issue = formula.evaluate(values, aggregates, notes)
        return value, FormulaIssue(kind=issue[0], message=issue[1]) if issue else None

    @classmethod
    def _calculate(
        cls,
        row: Cosmetic,
        plan: FormulaPlan,
        aggregates: Mapping[AggregateKey, AggregateResult] | None,
        wanted: Iterable[UUID] | None = None,
    ) -> dict[UUID, tuple[CellValue, FormulaIssue | None]]:
        """Формулы строки по порядку зависимостей, каждая считается один раз.

        Без агрегатов пропускаются формулы, которые от них зависят: их значение появится после расчёта области.
        """
        done: dict[UUID, tuple[CellValue, FormulaIssue | None]] = {}
        known: dict[UUID, CellValue] = {}
        notes: dict[UUID, str] = {}
        needed = set(plan.closure(wanted)) if wanted is not None else None
        for key, formula in plan.formulas.items():
            if (needed is not None and key not in needed) or (aggregates is None and key in plan.aggregated):
                continue
            value, issue = cls._evaluate(row, formula, aggregates, known, notes)
            known[key] = value
            if value is None and issue is not None:
                title = plan.titles[key]
                reason = "не рассчитан" if issue.kind == "error" else "пуст"
                notes[key] = f"Источник «{title}» {reason}: {issue.message}"
            done[key] = (value, issue)
        return done

    @classmethod
    def _aggregates(
        cls,
        plan: FormulaPlan,
        rows: list[Cosmetic],
        columns: list[CosmeticColumn],
        selected: Iterable[UUID] | None = None,
    ) -> dict[AggregateKey, AggregateResult]:
        """Каждый агрегат считается один раз по строкам области запроса.

        Агрегат над формульной колонкой считается по её значениям, ошибка строки даёт ошибку агрегата.
        """
        keys = {
            key
            for name, formula in plan.formulas.items()
            if selected is None or name in set(selected)
            for key in formula.aggregates
        }
        if len(rows) > MAX_AGGREGATE_ROWS:
            message = f"Агрегат недоступен: в области больше {MAX_AGGREGATE_ROWS} строк. Примените фильтр"
            return {key: (None, ("error", message)) for key in keys}
        by_id = {column.id: column for column in columns}
        computed: dict[UUID, list[tuple[CellValue, FormulaIssue | None]]] = {}
        for reference in {key.reference for key in keys if key.reference in plan.formulas}:
            computed[reference] = [cls._calculate(row, plan, None, [reference])[reference] for row in rows]

        def cell(row: Cosmetic, reference: UUID) -> CellValue:
            if reference == CosmeticColumnService.NAME_ID:
                return row.name
            value = row.values.get(reference)
            column = by_id[reference]
            return column.validate_value(value) if column.type == ColumnType.DICTIONARY else value

        result: dict[AggregateKey, AggregateResult] = {}
        for key in keys:
            if key.reference not in computed:
                result[key] = FormulaService.aggregate(key, [cell(row, key.reference) for row in rows])
                continue
            column = computed[key.reference]
            failed = next(
                (
                    (row, issue)
                    for row, (_, issue) in zip(rows, column, strict=True)
                    if issue and issue.kind == "error"
                ),
                None,
            )
            if failed is not None and failed[1] is not None:
                message = f"Ошибка в строке «{failed[0].name}»: {failed[1].message}"
                result[key] = (None, ("error", message))
            else:
                result[key] = FormulaService.aggregate(key, [value for value, _ in column])
        return result

    @classmethod
    def _row(
        cls,
        row: Cosmetic,
        columns: list[CosmeticColumn],
        plan: FormulaPlan,
        aggregates: Mapping[AggregateKey, AggregateResult] | None = None,
    ) -> TableRow:
        path = f"/api/cosmetics/rows/{row.id}"
        values: dict[str, CellValue] = {"name": row.name}
        endpoints = {"name": path}
        issues = {}
        computed = cls._calculate(row, plan, aggregates)
        for column in columns:
            if column.id in plan.formulas:
                value, issue = computed.get(column.id, (None, None))
                values[column.key] = value
                if issue is not None:
                    issues[column.key] = issue
                continue
            value = row.values.get(column.id)
            values[column.key] = column.validate_value(value) if column.type == ColumnType.DICTIONARY else value
            if column.editable:
                endpoints[column.key] = f"{path}/cells/{column.id}"
        return TableRow(uuid=row.id, values=values, endpoints=endpoints, formula_issues=issues)

    async def _layout(
        self, workspace: UUID
    ) -> tuple[list[CosmeticColumn], dict[UUID, tuple[str, ColumnType]], FormulaPlan, list[TableColumn]]:
        items = await self._columns.all_for_read(workspace)
        sources = CosmeticColumnService.formula_sources(items)
        plan = CosmeticColumnService.formula_plan(items, sources)
        columns = [self._name()]
        for item in items:
            output = None
            if item.id in plan.formulas:
                output = FormulaOutput(
                    expression=plan.formulas[item.id].render(sources), revision=item.formula_revision or 1
                )
            # Область агрегата определяет фильтр, поэтому по зависящей от него колонке фильтр недоступен.
            aggregated = item.id in plan.aggregated
            columns.append(
                TableColumn(
                    uuid=item.id,
                    movable=True,
                    configurable=True,
                    filterable=not aggregated,
                    sortable=item.id not in plan.joined,
                    operators=[] if aggregated else OPERATORS_BY_TYPE[item.type],
                    formula=output,
                    **item.model_dump(exclude={"id", "position", "formula_expression", "formula_revision"}),
                )
            )
        return items, sources, plan, columns

    async def columns(self, workspace: UUID) -> list[TableColumn]:
        return (await self._layout(workspace))[3]

    @staticmethod
    def _visible(columns: list[TableColumn], column_uuids: list[UUID] | None) -> list[TableColumn] | None:
        if column_uuids is None:
            return None
        selected = {*column_uuids, CosmeticColumnService.NAME_ID}
        visible = [column for column in columns if column.uuid in selected]
        if len(visible) != len(selected):
            raise ClientError("Колонка для отображения не найдена. Обновите таблицу")
        return visible

    @staticmethod
    def _project(rows: list[TableRow], visible: list[TableColumn] | None) -> list[TableRow]:
        if visible is None:
            return rows
        keys = [column.key for column in visible]
        return [
            TableRow(
                uuid=row.uuid,
                values={key: row.values[key] for key in keys},
                endpoints={key: row.endpoints[key] for key in keys if key in row.endpoints},
                formula_issues={key: row.formula_issues[key] for key in keys if key in row.formula_issues},
            )
            for row in rows
        ]

    async def row(self, workspace: UUID, row: UUID, column_uuids: list[UUID] | None = None) -> CosmeticTable:
        """Одна строка в том же виде, что страница таблицы: колонки и единственная строка."""
        items, sources, plan, columns = await self._layout(workspace)
        visible = self._visible(columns, column_uuids)
        stored = await self._rows.one(workspace, row)
        if stored is None:
            raise ClientError("Средство не найдено")
        aggregates = None
        if plan.aggregated:
            aggregates = self._aggregates(plan, await self._rows.all(workspace), items)
        return CosmeticTable(
            columns=columns,
            visible_column_uuids=[column.uuid for column in visible] if visible is not None else None,
            rows=self._project([self._row(stored, items, plan, aggregates)], visible),
            total=1,
            limit=1,
            offset=0,
            formula_context=CosmeticColumnService.formula_context(workspace, sources),
        )

    @staticmethod
    def _total_keys(query: TableSelection, columns: list[TableColumn]) -> list[tuple[AggregateKey, str]]:
        known = {column.uuid: column for column in columns}
        if len({(rule.column, rule.function) for rule in query.totals}) != len(query.totals):
            raise ClientError("Итог для колонки и функции указан дважды")
        keys = []
        for rule in query.totals:
            column = known.get(rule.column)
            if column is None:
                raise ClientError("Колонка для итога не найдена. Обновите таблицу")
            if not column.filterable:
                raise ClientError(f"Итог недоступен для колонки «{column.title}», она зависит от агрегата")
            if rule.function == "count_false":
                if column.type != ColumnType.BOOLEAN:
                    raise ClientError("Функция count_false доступна только для логической колонки")
            elif rule.function != "count_empty":
                aggregate_type(rule.function, column.type)
            keys.append((AggregateKey(rule.function, column.uuid, column.type, column.title), column.key))
        return keys

    @staticmethod
    def _totals(keys: list[tuple[AggregateKey, str]], rows: list[TableRow]) -> list[TableTotal]:
        result = []
        for key, column in keys:
            values = [row.values.get(column) for row in rows]
            issue = None
            value: CellValue
            if key.function == "count_empty":
                value = sum(1 for item in values if item is None or item == [])
            elif key.function == "count_false":
                value = sum(1 for item in values if item is False)
            else:
                value, issue = FormulaService.aggregate(key, values)
            output = FormulaIssue(kind=issue[0], message=issue[1]) if issue else None
            result.append(TableTotal(column=key.reference, function=key.function, value=value, issue=output))
        return result

    async def validate_selection(self, workspace: UUID, selection: TableSelection) -> None:
        columns = await self.columns(workspace)
        selected = selection.column_uuids or []
        if len(set(selected)) != len(selected):
            raise ClientError("Одну колонку нельзя выбрать для отображения дважды")
        self._visible(columns, selection.column_uuids)
        TableQueryService.predicate(selection, columns)
        TableQueryService.order(selection, columns, list[TableRow](), lambda row: row.values)
        self._total_keys(selection, columns)

    async def table(self, workspace: UUID, query: TableQuery | None = None, *, search: str = "") -> CosmeticTable:
        query = query or TableQuery()
        preset_id = query.preset_id
        if preset_id is not None:
            query = await self._presets.resolve(workspace, preset_id, query)
            search = ""
        page = query.pagination
        items, sources, plan, columns = await self._layout(workspace)
        visible = self._visible(columns, query.column_uuids)
        if preset_id is not None and visible is not None:
            by_uuid = {column.uuid: column for column in visible}
            name = CosmeticColumnService.NAME_ID
            selected = [name, *(key for key in query.column_uuids or [] if key != name)]
            visible = [by_uuid[key] for key in selected]
        predicate = TableQueryService.predicate(query, columns, search=search)
        filtered = bool(search or query.filter.groups)
        # Пустой список проверяет правила сортировки до чтения строк.
        TableQueryService.order(query, columns, list[TableRow](), lambda row: row.values)
        if query.totals and not filtered:
            raise ClientError("Итоги доступны только при активном фильтре")
        total_keys = self._total_keys(query, columns)
        aggregated = bool(plan.aggregated)
        totals: list[TableTotal] = []
        if filtered or query.sort or aggregated:
            # Формулы не хранятся, поэтому фильтр и порядок считаются над вычисленными значениями всех строк.
            # Колонки, зависящие от агрегатов, на этом проходе пусты: по ним нет фильтра, они считаются по области.
            matched = []
            for row in await self._rows.all(workspace):
                values = self._row(row, items, plan)
                if predicate(values.values):
                    matched.append((row, values))
            totals = self._totals(total_keys, [values for _, values in matched])
            aggregates = self._aggregates(plan, [row for row, _ in matched], items) if aggregated else None
            total = len(matched)
            if aggregated:
                if not query.sort:
                    matched = matched[page.offset : page.offset + page.limit]
                matched = [(row, self._row(row, items, plan, aggregates)) for row, _ in matched]
            found = [values for _, values in matched]
            if query.sort:
                found = TableQueryService.order(query, columns, found, lambda row: row.values)
                rows = found[page.offset : page.offset + page.limit]
            else:
                rows = found if aggregated else found[page.offset : page.offset + page.limit]
        else:
            total = await self._rows.count(workspace)
            stored = await self._rows.all(workspace, limit=page.limit, offset=page.offset)
            rows = [self._row(row, items, plan) for row in stored]
        return CosmeticTable(
            columns=columns,
            visible_column_uuids=[column.uuid for column in visible] if visible is not None else None,
            rows=self._project(rows, visible),
            total=total,
            limit=page.limit,
            offset=page.offset,
            formula_context=CosmeticColumnService.formula_context(workspace, sources),
            totals=totals,
        )

    async def formula_preview(self, workspace: UUID, draft: FormulaPreviewRequest) -> FormulaPreview:
        columns = await self._columns.all(workspace)
        current = next((item.title for item in columns if item.id == draft.column), None)
        formula, plan, key = CosmeticColumnService.compile_draft(
            workspace, columns, draft, draft.type, draft.column, current or "Новая формула"
        )
        needed = plan.closure([key])
        # Агрегаты и формулы-источники считаются по всей таблице, простой формуле хватает пяти строк.
        stored = await self._rows.all(workspace, limit=None if len(needed) > 1 or formula.aggregates else 5)
        aggregates = self._aggregates(plan, stored, columns, needed) if plan.aggregated else {}
        calculated = [
            self._calculate(row, plan, aggregates if key in plan.aggregated else None, needed) for row in stored
        ]
        rows = []
        for row, values in zip(stored[:5], calculated, strict=False):
            value, issue = values[key]
            rows.append(FormulaPreviewRow(uuid=row.id, name=row.name, value=value, issue=issue))
        shown = []
        for aggregate in sorted(formula.aggregates, key=lambda item: item.expression):
            value, found = aggregates[aggregate]
            output = FormulaIssue(kind=found[0], message=found[1]) if found else None
            shown.append(FormulaAggregate(expression=aggregate.expression, value=value, issue=output))
        titles = {source: title for source, (title, _) in CosmeticColumnService.formula_sources(columns).items()}
        dependencies = [
            FormulaDependency(uuid=source, title=titles[source], formula=source in plan.formulas)
            for source in sorted(formula.references, key=lambda item: titles[item])
        ]
        dependencies += [
            FormulaDependency(uuid=name, title=plan.titles[name], formula=True)
            for name in needed
            if name != key and name not in formula.references
        ]
        warnings = []
        for name in needed:
            if name == key:
                continue
            failed = sum(1 for values in calculated if getattr(values[name][1], "kind", None) == "error")
            if failed:
                warnings.append(f"Формула зависит от «{plan.titles[name]}», которая даёт ошибку на {failed} строках")
        return FormulaPreview(rows=rows, aggregates=shown, dependencies=dependencies, warnings=warnings[:5])
