import math
import re
from collections.abc import Callable
from datetime import date, time
from operator import eq, ge, gt, le, lt
from uuid import UUID

from core.entities import CellValue, ColumnType, FilterOperator, LogicOperator, SortDirection
from core.exceptions import ClientError
from core.schemas.api import FilterCondition, FilterValue, TableColumn, TableSelection

type RowValues = dict[str, CellValue]
type Predicate = Callable[[RowValues], bool]

MAX_PATTERN_LENGTH = 256
_COMPARATORS = {
    FilterOperator.GT: gt,
    FilterOperator.GTE: ge,
    FilterOperator.LT: lt,
    FilterOperator.LTE: le,
    FilterOperator.EQUALS: eq,
}
_DATETIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:00Z")


class TableQueryService:
    """Универсальные проверка, фильтрация и сортировка строк таблицы по значениям колонок."""

    @classmethod
    def predicate(cls, query: TableSelection, columns: list[TableColumn], *, search: str = "") -> Predicate:
        """Проверяет фильтр и собирает условие строки, где «и» приоритетнее «или»."""
        known = {column.uuid: column for column in columns}
        groups: list[tuple[LogicOperator | None, Predicate]] = []
        for index, group in enumerate(query.filter.groups):
            cls._check_logic(group.logic, index)
            conditions: list[tuple[LogicOperator | None, Predicate]] = []
            for position, condition in enumerate(group.conditions):
                cls._check_logic(condition.logic, position)
                column = known.get(condition.column)
                if column is None or not column.filterable:
                    raise ClientError("Колонка для фильтра не найдена. Обновите таблицу")
                conditions.append((condition.logic, cls._condition(column, condition)))
            groups.append((group.logic, cls._combine(conditions)))
        filtered = cls._combine(groups)
        if not search:
            return filtered
        if len(search) > MAX_PATTERN_LENGTH:
            raise ClientError(f"Шаблон поиска должен содержать до {MAX_PATTERN_LENGTH} символов")
        try:
            pattern = re.compile(search, re.IGNORECASE)
        except (re.error, OverflowError) as exc:
            raise ClientError("Некорректное регулярное выражение поиска") from exc

        def matches_name(values: RowValues) -> bool:
            name = values.get("name")
            return isinstance(name, str) and pattern.search(name) is not None

        return (lambda values: filtered(values) or matches_name(values)) if groups else matches_name

    @staticmethod
    def _check_logic(logic: LogicOperator | None, index: int) -> None:
        if (logic is None) != (index == 0):
            raise ClientError("Логика нужна всем условиям и группам, кроме первых")

    @staticmethod
    def _combine(items: list[tuple[LogicOperator | None, Predicate]]) -> Predicate:
        # «ИЛИ» начинает новую цепочку, внутри цепочки все элементы связаны «И».
        chains: list[list[Predicate]] = []
        for logic, predicate in items:
            if logic == LogicOperator.AND:
                chains[-1].append(predicate)
            else:
                chains.append([predicate])
        return lambda values: not chains or any(all(p(values) for p in chain) for chain in chains)

    @classmethod
    def _condition(cls, column: TableColumn, condition: FilterCondition) -> Predicate:
        operator = condition.operator
        if operator not in column.operators:
            raise ClientError(f"Действие недоступно для колонки «{column.title}»")
        key = column.key
        value = cls._value(column, condition)
        wanted = set(value) if isinstance(value, list) else set()
        if operator == FilterOperator.NOT_IN:
            return lambda row: not cls._chosen(row.get(key)) & wanted
        if operator == FilterOperator.IN:
            return lambda row: bool(cls._chosen(row.get(key)) & wanted)
        if operator == FilterOperator.CONTAINS:
            needle = str(value).casefold()
            return lambda row: isinstance(cell := row.get(key), str) and needle in cell.casefold()
        if operator == FilterOperator.REGEX:
            pattern = cls._pattern(str(value))
            return lambda row: isinstance(cell := row.get(key), str) and pattern.search(cell) is not None
        if operator == FilterOperator.IS:
            return lambda row: (cell := row.get(key)) is not None and cell is value
        compare = _COMPARATORS[operator]
        return lambda row: (cell := row.get(key)) is not None and compare(cell, value)

    @staticmethod
    def _chosen(cell: CellValue) -> set[str]:
        return set(cell) if isinstance(cell, list) else set()

    @staticmethod
    def _pattern(text: str) -> re.Pattern[str]:
        if len(text) > MAX_PATTERN_LENGTH:
            raise ClientError("Регулярное выражение не должно превышать 256 символов")
        try:
            return re.compile(text)
        except re.error as exc:
            raise ClientError("Некорректное регулярное выражение") from exc

    @classmethod
    def _value(cls, column: TableColumn, condition: FilterCondition) -> FilterValue:
        value = condition.value
        match column.type:
            case ColumnType.TEXT:
                ok = isinstance(value, str)
                if ok and condition.operator == FilterOperator.REGEX:
                    cls._pattern(str(value))
            case ColumnType.INTEGER:
                ok = type(value) is int and abs(value) < 2**53
            case ColumnType.DECIMAL:
                ok = isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)
            case ColumnType.BOOLEAN:
                ok = isinstance(value, bool)
            case ColumnType.DICTIONARY:
                ok = cls._options(column, value)
            case _:
                ok = cls._temporal(column.type, value)
        if not ok:
            raise ClientError(f"Значение не подходит для колонки «{column.title}»")
        return value

    @staticmethod
    def _options(column: TableColumn, value: FilterValue) -> bool:
        if not isinstance(value, list) or not value or len(set(value)) != len(value):
            return False
        try:
            chosen = {UUID(item) for item in value}
        except ValueError:
            return False
        return len(chosen) == len(value) and chosen <= {option.uuid for option in column.options or []}

    @staticmethod
    def _temporal(kind: ColumnType, value: FilterValue) -> bool:
        # Форматы фиксированной ширины, поэтому строки сравниваются так же, как моменты времени.
        if not isinstance(value, str):
            return False
        try:
            if kind == ColumnType.DATE:
                return date.fromisoformat(value).isoformat() == value
            if kind == ColumnType.TIME:
                return len(value) == 5 and time.fromisoformat(value).isoformat(timespec="minutes") == value
            return _DATETIME.fullmatch(value) is not None and bool(date.fromisoformat(value[:10]))
        except ValueError:
            return False

    @staticmethod
    def _order_key(column: TableColumn, cell: CellValue) -> str | float:
        if column.type == ColumnType.DICTIONARY:
            positions = {str(option.uuid): index for index, option in enumerate(column.options or [])}
            return min(positions.get(item, len(positions)) for item in cell) if isinstance(cell, list) else 0
        if isinstance(cell, str):
            return cell.casefold() if column.type == ColumnType.TEXT else cell
        return float(cell) if isinstance(cell, int | float) else 0.0

    @classmethod
    def _sort_key[T](cls, column: TableColumn, values: Callable[[T], RowValues]) -> Callable[[T], str | float]:
        return lambda item: cls._order_key(column, values(item).get(column.key))

    @classmethod
    def order[T](
        cls, query: TableSelection, columns: list[TableColumn], items: list[T], values: Callable[[T], RowValues]
    ) -> list[T]:
        """Сортирует по правилам, пустые значения в конце, равные сохраняют прежний порядок."""
        known = {column.uuid: column for column in columns}
        if len({rule.column for rule in query.sort}) != len(query.sort):
            raise ClientError("Одну колонку нельзя выбрать для сортировки дважды")
        rules = []
        for rule in query.sort:
            column = known.get(rule.column)
            if column is None or not column.sortable:
                raise ClientError("Колонка для сортировки не найдена. Обновите таблицу")
            rules.append((column, rule.direction))
        ordered = list(items)
        for column, direction in reversed(rules):
            filled = [item for item in ordered if values(item).get(column.key) is not None]
            empty = [item for item in ordered if values(item).get(column.key) is None]
            filled.sort(key=cls._sort_key(column, values), reverse=direction == SortDirection.DESC)
            ordered = filled + empty
        return ordered
