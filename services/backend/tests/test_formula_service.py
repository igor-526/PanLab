from uuid import UUID

import pytest

from core.entities import CellValue, ColumnType
from core.exceptions import ClientError
from core.services import CompiledFormula, FormulaService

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


def _aggregate(expression: str, result: ColumnType = ColumnType.DECIMAL):
    return FormulaService.compile(expression, result, SOURCES)


def _fold(expression: str, values: list, result: ColumnType = ColumnType.DECIMAL):
    formula = _aggregate(expression, result)
    (key,) = formula.aggregates
    return FormulaService.aggregate(key, values)


@pytest.mark.parametrize(
    ("expression", "values", "expected", "result"),
    [
        ('sum(col("Цена"))', [10, 30, None], (40, None), ColumnType.DECIMAL),
        ('sum(col("Цена"))', [], (0, None), ColumnType.DECIMAL),
        ('sum(col("Цена"))', [0, 0.5], (0.5, None), ColumnType.DECIMAL),
        ('avg(col("Цена"))', [10, 30, None], (20.0, None), ColumnType.DECIMAL),
        ('avg(col("Цена"))', [None], (None, ("empty", "Нет значений в колонке «Цена» для avg")), ColumnType.DECIMAL),
        ('min(col("Цена"))', [3, 1, 2], (1, None), ColumnType.DECIMAL),
        ('max(col("Цена"))', [], (None, ("empty", "Нет значений в колонке «Цена» для max")), ColumnType.DECIMAL),
        ('count(col("Цена"))', [0, None, 5], (2, None), ColumnType.INTEGER),
        ('count(col("Цена"))', [], (0, None), ColumnType.INTEGER),
        ('count(col("Цвет"))', [["a", "b"], ["a"], None, []], (3, None), ColumnType.INTEGER),
        ('count_distinct(col("Цвет"))', [["a", "b"], ["a"]], (2, None), ColumnType.INTEGER),
        ('count_distinct(col("Наименование"))', ["А", "а", "А"], (2, None), ColumnType.INTEGER),
        ('min(col("Наименование"))', ["б", "Б", "а"], ("Б", None), ColumnType.TEXT),
        ('count_true(col("Отметка"))', [True, False, None, True], (2, None), ColumnType.INTEGER),
        ('min(col("Срок годности"))', ["2027-02-01", "2026-12-31"], ("2026-12-31", None), ColumnType.DATE),
        ('join(col("Наименование"), ", ")', ["А", None, "Б"], ("А, Б", None), ColumnType.TEXT),
    ],
)
def test_aggregate_folding(expression: str, values: list, expected: tuple, result: ColumnType) -> None:
    assert _fold(expression, values, result) == expected


def test_aggregate_overflow_and_join_limit() -> None:
    assert _fold('sum(col("Объём, мл"))', [2**52, 2**52], ColumnType.INTEGER)[1] is not None
    key = _aggregate('join(col("Наименование"), "")', ColumnType.TEXT).aggregates
    value, issue = FormulaService.aggregate(next(iter(key)), ["я" * 3000, "я" * 3000])
    assert value is None and issue is not None and issue[0] == "error"


def test_aggregate_in_row_formula_and_dependencies() -> None:
    formula = _aggregate('col("Цена") / sum(col("Цена"))')
    (key,) = formula.aggregates
    assert formula.references == {PRICE}
    assert formula.expression == f'col_id("{PRICE}") / sum(col_id("{PRICE}"))'
    results = {key: (40, None)}
    assert formula.evaluate({PRICE: 10}, results) == (0.25, None)
    assert formula.evaluate({PRICE: None}, results) == (None, ("empty", "Не заполнена колонка «Цена»"))
    assert formula.evaluate({PRICE: 1}, {key: (0, None)}) == (None, ("error", "Деление на ноль"))
    assert formula.evaluate({PRICE: 1}, {key: (None, ("error", "Слишком много строк"))}) == (
        None,
        ("error", "Слишком много строк"),
    )
    assert formula.render(SOURCES) == 'col("Цена") / sum(col("Цена"))'
    compiled = FormulaService.compile(formula.expression, ColumnType.DECIMAL, SOURCES, bound=True)
    assert compiled.aggregates == formula.aggregates


@pytest.mark.parametrize(
    ("expression", "result"),
    [
        ('sum(col("Наименование"))', ColumnType.TEXT),
        ('avg(col("Цвет"))', ColumnType.DECIMAL),
        ('count_true(col("Цена"))', ColumnType.INTEGER),
        ('count_distinct(col("Отметка"))', ColumnType.INTEGER),
        ('min(col("Отметка"))', ColumnType.BOOLEAN),
        ('sum(col("Цена") + 1)', ColumnType.DECIMAL),
        ('sum(sum(col("Цена")))', ColumnType.DECIMAL),
        ('join(col("Наименование"), col("Наименование"))', ColumnType.TEXT),
        ('join(col("Наименование"), "12345678901234567")', ColumnType.TEXT),
        ('sum(col("Цена"), 1)', ColumnType.DECIMAL),
        ("sum()", ColumnType.DECIMAL),
        ('sum(col("Цена"))', ColumnType.TEXT),
    ],
)
def test_aggregate_rejects_invalid(expression: str, result: ColumnType) -> None:
    with pytest.raises(ClientError):
        FormulaService.compile(expression, result, SOURCES)


def test_aggregate_type_hint_and_call_limit() -> None:
    with pytest.raises(ClientError, match="Допустимо: числа"):
        _aggregate('sum(col("Наименование"))', ColumnType.TEXT)
    many = " + ".join(['sum(col("Цена"))'] * 11)
    with pytest.raises(ClientError, match="не более 10"):
        _aggregate(many)
    assert len(_aggregate(" + ".join(['sum(col("Цена"))'] * 10)).aggregates) == 1


def _compiled(expression: str, result: ColumnType, sources: dict) -> CompiledFormula:
    return FormulaService.compile(expression, result, sources)


def _graph(*rules: tuple[int, str, str]):
    """Формулы A, B, ... со ссылками друг на друга по названию, uuid из 100."""
    sources = dict(SOURCES)
    for key, title, _ in rules:
        sources[UUID(int=key)] = (title, ColumnType.DECIMAL)
    items = [(UUID(int=key), title, _compiled(expr, ColumnType.DECIMAL, sources)) for key, title, expr in rules]
    return FormulaService.plan(items)


def test_plan_orders_dependencies_and_marks_aggregates() -> None:
    plan = _graph((101, "B", 'col("A") * 2'), (100, "A", 'col("Цена") + 1'), (102, "C", 'col("B") / sum(col("A"))'))
    assert list(plan.formulas) == [UUID(int=100), UUID(int=101), UUID(int=102)]
    assert plan.aggregated == {UUID(int=102)} and plan.joined == frozenset()
    assert plan.dependents(UUID(int=100)) == [UUID(int=101), UUID(int=102)]
    assert plan.closure([UUID(int=101)]) == [UUID(int=100), UUID(int=101)]


def test_plan_rejects_cycles_with_chain_of_titles() -> None:
    with pytest.raises(ClientError, match="«A» → «B» → «A»"):
        _graph((100, "A", 'col("B")'), (101, "B", 'col("A")'))
    with pytest.raises(ClientError, match="«A» → «A»"):
        _graph((100, "A", 'col("A") + 1'))
    with pytest.raises(ClientError, match="Цикл формул"):
        _graph((100, "A", 'sum(col("B"))'), (101, "B", 'col("A")'))


def test_plan_limits_and_nested_aggregates() -> None:
    rules = [(100, "F0", 'col("Цена")')] + [(100 + i, f"F{i}", f'col("F{i - 1}")') for i in range(1, 8)]
    assert len(_graph(*rules).formulas) == 8
    with pytest.raises(ClientError, match="длиннее 8"):
        _graph(*rules, (108, "F8", 'col("F7")'))
    with pytest.raises(ClientError, match="не более 50"):
        _graph(*[(100 + i, f"G{i}", 'col("Цена")') for i in range(51)])
    with pytest.raises(ClientError, match="зависит от агрегата"):
        _graph((100, "A", 'sum(col("Цена"))'), (101, "B", 'max(col("A"))'))
    with pytest.raises(ClientError, match="зависит от агрегата"):
        _graph((100, "A", 'sum(col("Цена"))'), (101, "B", 'col("A") + 1'), (102, "C", 'max(col("B"))'))
    text_sources = {**SOURCES, UUID(int=100): ("J", ColumnType.TEXT)}
    joined = _compiled('join(col("Наименование"), ",")', ColumnType.TEXT, text_sources)
    chained = _compiled('col("J")', ColumnType.TEXT, text_sources)
    plan = FormulaService.plan([(UUID(int=100), "J", joined), (UUID(int=101), "K", chained)])
    assert plan.joined == {UUID(int=100), UUID(int=101)}


def test_notes_replace_default_empty_message() -> None:
    formula = _compiled('col("Цена") + 1', ColumnType.DECIMAL, SOURCES)
    assert formula.evaluate({PRICE: None}, None, {PRICE: "Источник «X» пуст"}) == (
        None,
        ("empty", "Источник «X» пуст"),
    )
