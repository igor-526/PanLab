from uuid import UUID

import pytest

from core.entities import CellValue, ColumnType
from core.exceptions import ClientError
from core.services import FormulaService

NAME = UUID(int=0)
EXPIRY = UUID(int=1)
OPENED = UUID(int=2)
MONTHS = UUID(int=3)
PRICE = UUID(int=4)
VOLUME = UUID(int=5)
FLAG = UUID(int=6)
OPTIONS = UUID(int=7)
SOURCES = {
    NAME: ("Наименование", ColumnType.TEXT),
    EXPIRY: ("Срок годности", ColumnType.DATE),
    OPENED: ("Дата открытия", ColumnType.DATE),
    MONTHS: ("Срок после открытия, мес.", ColumnType.INTEGER),
    PRICE: ("Цена", ColumnType.DECIMAL),
    VOLUME: ("Объём, мл", ColumnType.INTEGER),
    FLAG: ("Отметка", ColumnType.BOOLEAN),
    OPTIONS: ("Цвет", ColumnType.DICTIONARY),
}
EXPIRY_RULE = (
    'ifelse(is_empty(col("Дата открытия")), col("Срок годности"),'
    ' add_months(col("Дата открытия"), col("Срок после открытия, мес.")))'
)


@pytest.mark.parametrize(
    ("pack", "opened", "months", "expected", "missing"),
    [
        ("2027-02-15", None, None, "2027-02-15", None),
        ("2027-02-15", "2027-01-31", 1, "2027-02-28", None),
        ("2027-02-15", "2027-01-31", 0, "2027-01-31", None),
        ("2027-02-15", "2027-01-31", None, None, "Срок после открытия, мес."),
        (None, None, None, None, "Срок годности"),
    ],
)
def test_expiry(
    pack: str | None, opened: str | None, months: int | None, expected: str | None, missing: str | None
) -> None:
    formula = FormulaService.compile(EXPIRY_RULE, ColumnType.DATE, SOURCES)
    assert formula.references == {EXPIRY, OPENED, MONTHS}
    assert formula.evaluate({EXPIRY: pack, OPENED: opened, MONTHS: months}) == (
        expected,
        ("empty", f"Не заполнена колонка «{missing}»") if missing else None,
    )


def test_each_row_reports_result_independently() -> None:
    formula = FormulaService.compile('col("Цена") / col("Объём, мл")', ColumnType.DECIMAL, SOURCES)
    assert formula.evaluate({PRICE: 360, VOLUME: 120}) == (3.0, None)
    assert formula.evaluate({PRICE: 360, VOLUME: 0}) == (None, ("error", "Деление на ноль"))
    assert formula.evaluate({PRICE: 360}) == (None, ("empty", "Не заполнена колонка «Объём, мл»"))
    assert formula.evaluate({PRICE: 0, VOLUME: 1}) == (0.0, None)


def test_bound_reference_survives_rename_and_duplicate() -> None:
    original = FormulaService.compile('col("Цена")', ColumnType.DECIMAL, SOURCES)
    assert original.expression == f'col_id("{PRICE}")'
    current = SOURCES | {PRICE: ("Объём, мл", ColumnType.DECIMAL)}
    saved = FormulaService.compile(original.expression, ColumnType.DECIMAL, current, bound=True)
    rendered = saved.render(current)
    assert rendered == f'col("Объём, мл", "{PRICE}")'
    editable = FormulaService.compile(rendered, ColumnType.DECIMAL, current)
    assert editable.expression == saved.expression
    assert editable.evaluate({PRICE: 12.5, VOLUME: 2}) == (12.5, None)
    with pytest.raises(ClientError, match="несколько колонок"):
        FormulaService.compile('col("Объём, мл")', ColumnType.DECIMAL, current)
    with pytest.raises(ClientError, match="Сверьте название и UUID"):
        FormulaService.compile(f'col("Цена", "{PRICE}")', ColumnType.DECIMAL, current)


@pytest.mark.parametrize(
    ("expr", "type_", "expected"),
    [
        ("ifelse(false, 1 / 0, (2 + 3) * -2)", ColumnType.DECIMAL, -10.0),
        ("ifelse(true, 3, 1 / 0)", ColumnType.DECIMAL, 3.0),
        ("ifelse(null, 1 / 0, 2)", ColumnType.DECIMAL, None),
        ("ifelse(true, null, 2)", ColumnType.INTEGER, None),
        ("is_empty(false)", ColumnType.BOOLEAN, False),
        ("is_empty(0)", ColumnType.BOOLEAN, False),
        ('is_empty("")', ColumnType.BOOLEAN, False),
        ("is_empty(null)", ColumnType.BOOLEAN, True),
        ("1 + null", ColumnType.INTEGER, None),
        ("null + 2", ColumnType.INTEGER, None),
        ("+null", ColumnType.INTEGER, None),
        ("1e1 * 0.2", ColumnType.DECIMAL, 2.0),
        ("2 + 5 * 4", ColumnType.INTEGER, 22),
        ("2 - (5 - 4)", ColumnType.INTEGER, 1),
        ("true != (2 < 1)", ColumnType.BOOLEAN, True),
        ("(2 <= 1) == (false == false)", ColumnType.BOOLEAN, False),
        ("2 >= 2.0", ColumnType.BOOLEAN, True),
        ("3 > 0", ColumnType.BOOLEAN, True),
        ('"А" < "Б"', ColumnType.BOOLEAN, True),
        ('add_months(date("2028-03-31"), -1)', ColumnType.DATE, "2028-02-29"),
        ('add_months(date("2027-01-15"), 13)', ColumnType.DATE, "2028-02-15"),
        ('"Кавычки \\" и \\u263a"', ColumnType.TEXT, 'Кавычки " и ☺'),
    ],
)
def test_literals_and_operations_round_trip(expr: str, type_: ColumnType, expected: CellValue) -> None:
    formula = FormulaService.compile(expr, type_, {})
    stored = FormulaService.compile(formula.expression, type_, {}, bound=True)
    rendered = FormulaService.compile(stored.render({}), type_, {})
    for candidate in (formula, stored, rendered):
        value, issue = candidate.evaluate({})
        assert value == expected
        assert type(value) is type(expected)
        assert issue is None


def test_source_cell_types() -> None:
    for type_, literal in [(ColumnType.TIME, "23:01"), (ColumnType.DATETIME, "2027-01-01T00:01:00Z")]:
        formulas = FormulaService.compile('col("Время")', type_, {MONTHS: ("Время", type_)})
        assert formulas.evaluate({MONTHS: literal}) == (literal, None)
    dictionary = FormulaService.compile('is_empty(col("Цвет"))', ColumnType.BOOLEAN, SOURCES)
    assert dictionary.evaluate({}) == (True, None)
    assert dictionary.evaluate({OPTIONS: [str(UUID(int=10))]}) == (False, None)
    flags = FormulaService.compile('is_empty(col("Отметка"))', ColumnType.BOOLEAN, SOURCES)
    assert flags.evaluate({FLAG: False}) == (False, None)
    name = FormulaService.compile('col("Наименование")', ColumnType.TEXT, SOURCES)
    assert name.evaluate({NAME: "Крем"}) == ("Крем", None)


@pytest.mark.parametrize(
    ("expr", "type_", "message"),
    [
        ("", ColumnType.INTEGER, "синтаксис"),
        ("1 +", ColumnType.INTEGER, "синтаксис"),
        ("1 2", ColumnType.INTEGER, "синтаксис"),
        ("(1 + 2", ColumnType.INTEGER, "синтаксис"),
        ('"текст".upper()', ColumnType.TEXT, "синтаксис"),
        ('"текст"[0]', ColumnType.TEXT, "синтаксис"),
        ("[1, 2]", ColumnType.INTEGER, "синтаксис"),
        ('{"a": 1}', ColumnType.INTEGER, "синтаксис"),
        ('f"текст"', ColumnType.TEXT, "неизвестная"),
        ("lambda", ColumnType.TEXT, "неизвестная"),
        ('open("file")', ColumnType.TEXT, "неизвестная"),
        ("2 ** 8", ColumnType.INTEGER, "операция"),
        ("1 // 2", ColumnType.INTEGER, "операция"),
        ("1 < 2 < 3", ColumnType.BOOLEAN, "за одну операцию"),
        ('col("Нет")', ColumnType.DATE, "не найдена"),
        ('col("Цена", "нет")', ColumnType.DECIMAL, "UUID"),
        (f'col("Цена", "{UUID(int=25)}")', ColumnType.DECIMAL, "не найдена"),
        ("col(5)", ColumnType.DATE, "в кавычках"),
        ("col()", ColumnType.DATE, "количество аргументов"),
        ('date("20270131")', ColumnType.DATE, "ГГГГ-ММ-ДД"),
        ('date("2027-02-30")', ColumnType.DATE, "ГГГГ-ММ-ДД"),
        ("date(1)", ColumnType.DATE, "ГГГГ-ММ-ДД"),
        ('add_months(date("2027-01-31"), 1.0)', ColumnType.DATE, "целое число месяцев"),
        ('add_months("2027-01-31", 1)', ColumnType.DATE, "целое число месяцев"),
        ("ifelse(0, 1, 2)", ColumnType.INTEGER, "логическим значением"),
        ('ifelse(true, "текст", 2)', ColumnType.INTEGER, "несовместимые типы"),
        ('ifelse(true, 3, col("Нет"))', ColumnType.INTEGER, "не найдена"),
        ('-"текст"', ColumnType.INTEGER, "число"),
        ('"а" + "б"', ColumnType.INTEGER, "арифметика"),
        ("1 - true", ColumnType.INTEGER, "несовместимые типы"),
        ("true < false", ColumnType.BOOLEAN, "Сравнение недоступно"),
        ('col("Цвет") == col("Цвет")', ColumnType.BOOLEAN, "Сравнение недоступно"),
        ('col("Цвет")', ColumnType.DICTIONARY, "справочника"),
        ("true", ColumnType.INTEGER, "выбранным типом"),
        ("4 / 2", ColumnType.INTEGER, "выбранным типом"),
        ("1e999", ColumnType.DECIMAL, "допустимый диапазон"),
        ('"\\ud800"', ColumnType.TEXT, "недопустимый символ"),
    ],
)
def test_invalid_expression(expr: str, type_: ColumnType, message: str) -> None:
    with pytest.raises(ClientError, match="(?i)" + message):
        FormulaService.compile(expr, type_, SOURCES)


def test_limits() -> None:
    def balanced_sum(terms: int) -> str:
        if terms == 1:
            return "1"
        return f"({balanced_sum(terms // 2)} + {balanced_sum(terms - terms // 2)})"

    for bound in (True, False):
        with pytest.raises(ClientError, match="32768 символов"):
            FormulaService.compile(" " * 32768 + "1", ColumnType.INTEGER, {}, bound=bound)
    assert FormulaService.compile(balanced_sum(128), ColumnType.INTEGER, {}).evaluate({}) == (128, None)
    with pytest.raises(ClientError, match="256 узлов"):
        FormulaService.compile(balanced_sum(129), ColumnType.INTEGER, {})
    with pytest.raises(ClientError, match="32 уровней"):
        FormulaService.compile("-" * 32 + "1", ColumnType.INTEGER, {})
    with pytest.raises(ClientError, match="32 уровней"):
        FormulaService.compile("(" * 100 + "1" + ")" * 100, ColumnType.INTEGER, {})


@pytest.mark.parametrize(
    ("expr", "type_"),
    [
        ("9007199254740991 + 1", ColumnType.INTEGER),
        ("9007199254740992", ColumnType.INTEGER),
        ("1e308 * 100", ColumnType.DECIMAL),
        ('add_months(date("9999-12-31"), 1)', ColumnType.DATE),
        ('add_months(date("0001-01-01"), -1)', ColumnType.DATE),
    ],
)
def test_out_of_range_result(expr: str, type_: ColumnType) -> None:
    formula = FormulaService.compile(expr, type_, {})
    value, issue = formula.evaluate({})
    assert value is None
    assert issue and issue[0] == "error" and "выходит за допустимый диапазон" in issue[1]


def test_damaged_row_value_remains_local() -> None:
    addition = FormulaService.compile('add_months(col("Дата открытия"), 1)', ColumnType.DATE, SOURCES)
    assert addition.evaluate({OPENED: False}) == (
        None,
        ("error", "Для прибавления месяцев требуются дата и целое число месяцев"),
    )
    assert addition.evaluate({OPENED: "Некорректная дата"}) == (
        None,
        ("error", "Не удалось вычислить формулу по исходным значениям"),
    )
    assert addition.evaluate({OPENED: "2027-01-31"}) == ("2027-02-28", None)


def test_name_shaped_like_uuid_and_explicit_reference_are_distinct() -> None:
    sources = SOURCES | {VOLUME: (str(PRICE), ColumnType.INTEGER)}
    named = FormulaService.compile(f'col("{PRICE}")', ColumnType.INTEGER, sources)
    identified = FormulaService.compile(f'col_id("{PRICE}")', ColumnType.DECIMAL, sources)
    values = {PRICE: 65.5, VOLUME: 7}
    assert named.references == {VOLUME}
    assert named.evaluate(values) == (7, None)
    assert identified.references == {PRICE}
    assert identified.evaluate(values) == (65.5, None)
    with pytest.raises(ClientError, match="не найдена"):
        FormulaService.compile(f'col_id("{UUID(int=25)}")', ColumnType.DATE, sources)
    with pytest.raises(ClientError, match="количество аргументов"):
        FormulaService.compile(f'col_id("Цена", "{PRICE}")', ColumnType.DECIMAL, sources)


@pytest.mark.parametrize("length", [17_000, 100_000])
def test_compact_render_for_long_renamed_source(length: int) -> None:
    initial = FormulaService.compile('col("Цена") + col("Цена")', ColumnType.DECIMAL, SOURCES)
    renamed = SOURCES | {PRICE: ("Я" * length, ColumnType.DECIMAL)}
    saved = FormulaService.compile(initial.expression, ColumnType.DECIMAL, renamed, bound=True)
    output = saved.render(renamed)
    assert output == f'col_id("{PRICE}") + col_id("{PRICE}")'
    updated = FormulaService.compile(output, ColumnType.DECIMAL, renamed)
    assert updated.expression == initial.expression
    assert updated.evaluate({PRICE: 10.5}) == (21.0, None)


def test_canonical_expansion_limit_and_unicode_length() -> None:
    exact = '"' + "Я" * 32766 + '"'
    formula = FormulaService.compile(exact, ColumnType.TEXT, SOURCES)
    assert formula.expression == exact
    assert formula.render(SOURCES) == exact
    almost = '"' + "Я" * 32728 + '"'
    expression = f'ifelse(true,{almost},col("Наименование"))'
    assert len(expression) < 32768
    with pytest.raises(ClientError, match="запись с UUID"):
        FormulaService.compile(expression, ColumnType.TEXT, SOURCES)
