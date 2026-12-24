from enum import StrEnum

from .cosmetic_column import ColumnType


class FilterOperator(StrEnum):
    """Действие условия фильтрации; набор допустимых действий зависит от типа колонки."""

    EQUALS = "equals"
    CONTAINS = "contains"
    REGEX = "regex"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IS = "is"
    IN = "in"
    NOT_IN = "not_in"


class LogicOperator(StrEnum):
    """Логическая связка условий или групп условий."""

    AND = "and"
    OR = "or"


class SortDirection(StrEnum):
    """Направление сортировки; в интерфейсе asc называется прямым, desc обратным."""

    ASC = "asc"
    DESC = "desc"


_COMPARISON = [FilterOperator.GT, FilterOperator.GTE, FilterOperator.LT, FilterOperator.LTE, FilterOperator.EQUALS]

# Единственное место, где перечислены допустимые действия: по нему проверяется запрос и строится ответ для UI.
OPERATORS_BY_TYPE: dict[ColumnType, list[FilterOperator]] = {
    ColumnType.TEXT: [FilterOperator.EQUALS, FilterOperator.CONTAINS, FilterOperator.REGEX],
    ColumnType.INTEGER: _COMPARISON,
    ColumnType.DECIMAL: _COMPARISON,
    ColumnType.DATE: _COMPARISON,
    ColumnType.TIME: _COMPARISON,
    ColumnType.DATETIME: _COMPARISON,
    ColumnType.BOOLEAN: [FilterOperator.IS],
    ColumnType.DICTIONARY: [FilterOperator.IN, FilterOperator.NOT_IN],
}
