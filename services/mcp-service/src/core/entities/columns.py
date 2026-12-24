from enum import StrEnum


class ColumnType(StrEnum):
    """Тип значения колонки, значения совпадают с backend."""

    TEXT = "text"
    INTEGER = "integer"
    DECIMAL = "decimal"
    DATE = "date"
    TIME = "time"
    DATETIME = "datetime"
    BOOLEAN = "boolean"
    DICTIONARY = "dictionary"
