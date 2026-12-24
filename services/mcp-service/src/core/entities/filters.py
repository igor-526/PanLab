from enum import StrEnum


class FilterOperator(StrEnum):
    """Действие условия фильтра, значения совпадают с backend."""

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
    """Связка условий или групп условий."""

    AND = "and"
    OR = "or"


class SortDirection(StrEnum):
    """Направление сортировки."""

    ASC = "asc"
    DESC = "desc"
