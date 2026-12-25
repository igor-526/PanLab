import json
import math
import operator
import re
from calendar import monthrange
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from core.entities import CellValue, ColumnType
from core.exceptions import ClientError

type _Sources = Mapping[UUID, tuple[str, ColumnType]]
type _Issue = tuple[Literal["empty", "error"], str]
type _Number = int | float
type _Constant = str | int | float | bool | None

MAX_AGGREGATE_ROWS = 5000
MAX_CHAIN = 8
MAX_FORMULAS = 50
_MAX_AGGREGATES = 10
_MAX_SEPARATOR = 16
_MAX_JOIN_LENGTH = 4096
_MAX_LENGTH = 32768
_MAX_NODES = 256
_MAX_DEPTH = 32
_SYNTAX_ERROR = "Не удалось разобрать выражение формулы. Проверьте синтаксис"
_COMPLEXITY_ERROR = "Упростите формулу: допускается не более 256 узлов и 32 уровней вложенности"
_NUMERIC = {ColumnType.INTEGER, ColumnType.DECIMAL}
_ORDERED = {
    ColumnType.INTEGER,
    ColumnType.DECIMAL,
    ColumnType.TEXT,
    ColumnType.DATE,
    ColumnType.TIME,
    ColumnType.DATETIME,
}
# Допустимые типы колонки для каждой функции и подсказка для сообщения об ошибке.
_AGGREGATE_SOURCES = {
    "sum": (_NUMERIC, "числа"),
    "avg": (_NUMERIC, "числа"),
    "min": (_ORDERED, "числа, текст, дата, время и дата со временем"),
    "max": (_ORDERED, "числа, текст, дата, время и дата со временем"),
    "count": (set(ColumnType), "любой тип"),
    "count_distinct": (set(ColumnType) - {ColumnType.BOOLEAN}, "любой тип, кроме логического"),
    "count_true": ({ColumnType.BOOLEAN}, "логическое значение"),
    "join": ({ColumnType.TEXT}, "текст"),
}
AGGREGATES = frozenset(_AGGREGATE_SOURCES)
_PRECEDENCE = {"==": 1, "!=": 1, "<": 1, "<=": 1, ">": 1, ">=": 1, "+": 2, "-": 2, "*": 3, "/": 3}
_ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}
_COMPARISONS = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}
_TOKEN = re.compile(
    r'\s+|"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"'
    r"|[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|[a-zA-Z_][a-zA-Z_0-9]*"
    r"|==|!=|<=|>=|[<>()+,*/-]"
)


@dataclass(frozen=True, slots=True)
class AggregateKey:
    """Агрегат по колонке: определяет, какие значения и как сворачиваются."""

    function: str
    reference: UUID
    source_type: ColumnType
    title: str
    separator: str | None = None

    @property
    def expression(self) -> str:
        """Читаемая запись агрегата для ответов проверки."""
        column = f"col({json.dumps(self.title, ensure_ascii=False)})"
        if self.separator is None:
            return f"{self.function}({column})"
        return f"{self.function}({column}, {json.dumps(self.separator, ensure_ascii=False)})"


type AggregateResult = tuple[CellValue, _Issue | None]


def aggregate_type(function: str, source: ColumnType) -> ColumnType:
    """Тип результата агрегата или отказ, если функция не подходит типу колонки."""
    allowed, hint = _AGGREGATE_SOURCES[function]
    if source not in allowed:
        raise ClientError(f"Функция {function} не подходит для колонки типа {source}. Допустимо: {hint}")
    if function in {"sum", "min", "max"}:
        return source
    if function == "avg":
        return ColumnType.DECIMAL
    return ColumnType.TEXT if function == "join" else ColumnType.INTEGER


def _compatible(first: ColumnType | None, second: ColumnType | None) -> ColumnType | None:
    if first is None or first == second:
        return second
    if second is None:
        return first
    if first in _NUMERIC and second in _NUMERIC:
        return ColumnType.DECIMAL
    raise ClientError("Операнды или ветви формулы имеют несовместимые типы")


@dataclass(frozen=True, slots=True)
class _Expression:
    """Узел разрешённого выражения после статической проверки."""

    kind: str
    type: ColumnType | None
    args: tuple[_Expression, ...] = ()
    constant: _Constant = None
    reference: UUID | None = None
    aggregate: AggregateKey | None = None

    @property
    def precedence(self) -> int:
        if self.kind in _PRECEDENCE and len(self.args) == 2:
            return _PRECEDENCE[self.kind]
        if self.kind in _ARITHMETIC:
            return 4
        return 5

    def fragments(self, sources: _Sources | None, duplicates: set[str], minimum: int = 0) -> Iterator[str | None]:
        if self.reference is not None:
            uuid = str(self.reference)
            if sources is None:
                yield f'col_id("{uuid}")'
                return
            title = sources[self.reference][0]
            if len(title) > _MAX_LENGTH:
                yield None
                return
            encoded = json.dumps(title, ensure_ascii=False)
            yield f'col({encoded}, "{uuid}")' if title in duplicates else f"col({encoded})"
            return
        if self.kind == "literal":
            yield json.dumps(self.constant, ensure_ascii=False)
            return
        if self.kind == "date":
            yield f"date({json.dumps(self.constant)})"
            return
        precedence = self.precedence
        if self.kind in _PRECEDENCE:
            grouped = precedence < minimum
            if grouped:
                yield "("
            if len(self.args) == 1:
                yield self.kind
                yield from self.args[0].fragments(sources, duplicates, precedence)
            else:
                left, right = self.args
                # Сравнения не образуют цепочки; правая группировка влияет и на арифметику.
                yield from left.fragments(sources, duplicates, precedence + (self.kind in _COMPARISONS))
                yield f" {self.kind} "
                yield from right.fragments(sources, duplicates, precedence + 1)
            if grouped:
                yield ")"
            return
        yield self.kind + "("
        for index, arg in enumerate(self.args):
            if index:
                yield ", "
            yield from arg.fragments(sources, duplicates)
        yield ")"


def _render(node: _Expression, sources: _Sources | None = None, duplicates: set[str] | None = None) -> str | None:
    # Ограничиваем размер и при повторяющихся ссылках на длинное имя.
    remaining = _MAX_LENGTH
    fragments = []
    for fragment in node.fragments(sources, duplicates or set()):
        if fragment is None or len(fragment) > remaining:
            return None
        fragments.append(fragment)
        remaining -= len(fragment)
    return "".join(fragments)


class _Parser:
    """Разбирает только токены языка формул и связывает ссылки во время построения выражения."""

    def __init__(self, expression: str, sources: _Sources, *, bound: bool) -> None:
        self.sources = sources
        self.bound = bound
        self.titles: dict[str, list[UUID]] = {}
        if not bound:
            for reference, (title, _) in sources.items():
                self.titles.setdefault(title, []).append(reference)
        self.tokens: list[str] = []
        index = 0
        while index < len(expression):
            match = _TOKEN.match(expression, index)
            if match is None:
                raise ClientError(_SYNTAX_ERROR)
            if not match[0].isspace():
                self.tokens.append(match[0])
            index = match.end()
        self.tokens.append("")
        self.index = 0

    def parse(self) -> _Expression:
        result = self._expression(0, 1)
        if self._peek():
            raise ClientError(_SYNTAX_ERROR)
        return result

    def _peek(self) -> str:
        return self.tokens[self.index]

    def _take(self) -> str:
        token = self._peek()
        if not token:
            raise ClientError(_SYNTAX_ERROR)
        self.index += 1
        return token

    def _require(self, token: str) -> None:
        if self._take() != token:
            raise ClientError(_SYNTAX_ERROR)

    def _expression(self, minimum: int, depth: int) -> _Expression:
        # Отдельный предел рекурсии защищает парсер от длинной цепочки скобок.
        if depth > 2 * _MAX_DEPTH:
            raise ClientError(_COMPLEXITY_ERROR)
        left = self._prefix(depth)
        compared = False
        while (precedence := _PRECEDENCE.get(self._peek(), -1)) >= minimum:
            op = self._take()
            if op in _COMPARISONS:
                if compared:
                    raise ClientError("Сравнивайте два значения за одну операцию")
                compared = True
            right = self._expression(precedence + 1, depth + 1)
            left = self._binary(op, left, right)
        return left

    def _prefix(self, depth: int) -> _Expression:
        token = self._take()
        if token == "(":
            node = self._expression(0, depth + 1)
            self._require(")")
            return node
        if token in {"+", "-"}:
            child = self._expression(4, depth + 1)
            if child.type is not None and child.type not in _NUMERIC:
                raise ClientError("Укажите число для арифметической операции")
            return _Expression(token, child.type, (child,))
        if token == "null":
            return _Expression("literal", None)
        if token in {"true", "false"}:
            return _Expression("literal", ColumnType.BOOLEAN, constant=token == "true")
        if token.startswith('"'):
            text: str = json.loads(token)
            if any("\ud800" <= char <= "\udfff" for char in text):
                raise ClientError("Строка формулы содержит недопустимый символ")
            return _Expression("literal", ColumnType.TEXT, constant=text)
        if token[0].isdigit():
            return self._numeric_literal(token)
        if token not in {"col", "col_id", "date", "is_empty", "ifelse", "add_months"} | AGGREGATES:
            raise ClientError("В формуле указана неизвестная функция, константа или операция")
        self._require("(")
        args = []
        if self._peek() != ")":
            args.append(self._expression(0, depth + 1))
            while self._peek() == ",":
                self._take()
                args.append(self._expression(0, depth + 1))
        self._require(")")
        return self._function(token, tuple(args))

    @staticmethod
    def _numeric_literal(token: str) -> _Expression:
        try:
            if "." in token or "e" in token.lower():
                value = float(token)
                if math.isfinite(value):
                    return _Expression("literal", ColumnType.DECIMAL, constant=value)
            else:
                return _Expression("literal", ColumnType.INTEGER, constant=int(token))
        except ValueError:
            pass
        raise ClientError("Числовая константа формулы выходит за допустимый диапазон")

    @staticmethod
    def _binary(op: str, left: _Expression, right: _Expression) -> _Expression:
        result = _compatible(left.type, right.type)
        if op in _COMPARISONS:
            if result == ColumnType.DICTIONARY or (result == ColumnType.BOOLEAN and op not in {"==", "!="}):
                raise ClientError("Сравнение недоступно для этого типа")
            return _Expression(op, ColumnType.BOOLEAN, (left, right))
        if result is not None and result not in _NUMERIC:
            raise ClientError("Арифметика доступна только для чисел")
        return _Expression(op, ColumnType.DECIMAL if op == "/" else result, (left, right))

    def _function(self, function: str, args: tuple[_Expression, ...]) -> _Expression:
        lengths = {
            "col": (1, 2),
            "col_id": (1,),
            "date": (1,),
            "is_empty": (1,),
            "ifelse": (3,),
            "add_months": (2,),
            **{name: (2,) if name == "join" else (1,) for name in AGGREGATES},
        }
        if len(args) not in lengths[function]:
            raise ClientError("Проверьте количество аргументов функции " + function)
        if function in AGGREGATES:
            return self._aggregate(function, args)
        if function in {"col", "col_id"}:
            if self.bound and function == "col":
                raise ClientError("Сохранённое выражение должно ссылаться на колонки по UUID")
            strings = [arg.constant for arg in args if arg.kind == "literal" and isinstance(arg.constant, str)]
            if len(strings) != len(args):
                raise ClientError("Укажите название и, при необходимости, UUID колонки в кавычках")
            reference = self._reference(function, strings)
            return _Expression("col", self.sources[reference][1], reference=reference)
        if function == "date":
            raw = args[0].constant
            if args[0].kind == "literal" and isinstance(raw, str):
                try:
                    if date.fromisoformat(raw).isoformat() == raw:
                        return _Expression("date", ColumnType.DATE, constant=raw)
                except ValueError:
                    pass
            raise ClientError("Укажите дату в формате ГГГГ-ММ-ДД")
        if function == "is_empty":
            return _Expression(function, ColumnType.BOOLEAN, args)
        if function == "ifelse":
            if args[0].type not in {None, ColumnType.BOOLEAN}:
                raise ClientError("Условие должно быть логическим значением")
            return _Expression(function, _compatible(args[1].type, args[2].type), args)
        if args[0].type not in {None, ColumnType.DATE} or args[1].type not in {None, ColumnType.INTEGER}:
            raise ClientError("Укажите дату и целое число месяцев")
        return _Expression(function, ColumnType.DATE, args)

    def _aggregate(self, function: str, args: tuple[_Expression, ...]) -> _Expression:
        column = args[0]
        if column.kind != "col" or column.reference is None or column.type is None:
            raise ClientError(
                f'Агрегат принимает одну колонку, например {function}(col("Цена")). '
                "Выражения и вложенные агрегаты не поддерживаются"
            )
        result = aggregate_type(function, column.type)
        separator = None
        if function == "join":
            raw = args[1].constant
            if args[1].kind != "literal" or not isinstance(raw, str) or len(raw) > _MAX_SEPARATOR:
                raise ClientError(f"Укажите разделитель в кавычках не длиннее {_MAX_SEPARATOR} символов")
            separator = raw
        key = AggregateKey(function, column.reference, column.type, self.sources[column.reference][0], separator)
        return _Expression(function, result, args, aggregate=key)

    def _reference(self, function: str, strings: list[str]) -> UUID:
        if function == "col" and len(strings) == 1:
            matches = self.titles.get(strings[0], [])
            if not matches:
                raise ClientError("Исходная колонка не найдена. Проверьте название в списке источников")
            if len(matches) > 1:
                raise ClientError("Найдено несколько колонок с таким названием. Укажите UUID источника")
            return matches[0]
        try:
            reference = UUID(strings[-1])
        except ValueError as exc:
            raise ClientError("Укажите UUID исходной колонки в правильном формате") from exc
        source = self.sources.get(reference)
        if source is None or (function == "col" and strings[0] != source[0]):
            raise ClientError("Исходная колонка не найдена. Сверьте название и UUID со списком источников")
        return reference


def _number(value: CellValue) -> _Number:
    if isinstance(value, int | float) and not isinstance(value, bool):
        return value
    raise ClientError("Для вычисления требуется число")


def _finite(value: _Number) -> _Number:
    if (isinstance(value, int) and abs(value) >= 2**53) or (isinstance(value, float) and not math.isfinite(value)):
        raise ClientError("Числовой результат выходит за допустимый диапазон")
    return value


def _evaluate(
    node: _Expression,
    values: Mapping[UUID, CellValue],
    sources: _Sources,
    aggregates: Mapping[AggregateKey, AggregateResult],
    notes: Mapping[UUID, str],
) -> tuple[CellValue, _Issue | None]:
    if node.aggregate is not None:
        if node.aggregate not in aggregates:
            raise ClientError("Агрегат не рассчитан для этого запроса")
        value, issue = aggregates[node.aggregate]
        if issue is not None and issue[0] == "error":
            raise ClientError(issue[1])
        return value, issue
    if node.reference is not None:
        value = values.get(node.reference)
        if value is None:
            if node.reference in notes:
                return None, ("empty", notes[node.reference])
            return None, ("empty", f"Не заполнена колонка «{sources[node.reference][0]}»")
        return value, None
    if node.kind in {"literal", "date"}:
        constant = node.constant
        if isinstance(constant, int | float) and not isinstance(constant, bool):
            return _finite(constant), None
        return constant, None
    first, issue = _evaluate(node.args[0], values, sources, aggregates, notes)
    if node.kind == "is_empty":
        return first is None, None
    if first is None:
        return None, issue
    if node.kind == "ifelse":
        return _evaluate(node.args[1] if first else node.args[2], values, sources, aggregates, notes)
    if len(node.args) == 1:
        number = _number(first)
        return _finite(number if node.kind == "+" else -number), None
    second, issue = _evaluate(node.args[1], values, sources, aggregates, notes)
    if second is None:
        return None, issue
    if node.kind == "add_months":
        return _add_months(first, second), None
    if node.kind in _COMPARISONS:
        return _COMPARISONS[node.kind](first, second), None
    if node.kind == "/" and second == 0:
        raise ClientError("Деление на ноль")
    return _finite(_ARITHMETIC[node.kind](_number(first), _number(second))), None


def _add_months(value: CellValue, months: CellValue) -> str:
    if not isinstance(value, str) or not isinstance(months, int) or isinstance(months, bool):
        raise ClientError("Для прибавления месяцев требуются дата и целое число месяцев")
    initial = date.fromisoformat(value)
    year, month = divmod(initial.year * 12 + initial.month - 1 + months, 12)
    if not 1 <= year <= 9999:
        raise ClientError("Рассчитанная дата выходит за допустимый диапазон")
    month += 1
    return date(year, month, min(initial.day, monthrange(year, month)[1])).isoformat()


@dataclass(frozen=True, slots=True)
class CompiledFormula:
    """Проверенное выражение, которое можно использовать для всей таблицы."""

    expression: str
    references: frozenset[UUID]
    aggregates: frozenset[AggregateKey]
    _root: _Expression
    _result_type: ColumnType
    _sources: _Sources

    def render(self, sources: _Sources) -> str:
        duplicates = {title for title, count in Counter(title for title, _ in sources.values()).items() if count > 1}
        return _render(self._root, sources, duplicates) or self.expression

    def evaluate(
        self,
        values: Mapping[UUID, CellValue],
        aggregates: Mapping[AggregateKey, AggregateResult] | None = None,
        notes: Mapping[UUID, str] | None = None,
    ) -> tuple[CellValue, _Issue | None]:
        try:
            value, issue = _evaluate(self._root, values, self._sources, aggregates or {}, notes or {})
            if value is not None and self._result_type == ColumnType.DECIMAL:
                value = _finite(float(_number(value)))
            return value, issue
        except ClientError as exc:
            return None, ("error", exc.detail)
        except TypeError, ValueError, OverflowError:
            return None, ("error", "Не удалось вычислить формулу по исходным значениям")


@dataclass(frozen=True, slots=True)
class FormulaPlan:
    """Граф формул таблицы: порядок вычисления и признаки зависимости от агрегатов."""

    formulas: dict[UUID, CompiledFormula]
    titles: dict[UUID, str]
    aggregated: frozenset[UUID]
    joined: frozenset[UUID]

    def closure(self, references: Iterable[UUID]) -> list[UUID]:
        """Формулы, нужные для вычисления ссылок, в порядке вычисления."""
        needed: set[UUID] = set()
        pending = [ref for ref in references if ref in self.formulas]
        while pending:
            current = pending.pop()
            if current not in needed:
                needed.add(current)
                pending.extend(ref for ref in self.formulas[current].references if ref in self.formulas)
        return [key for key in self.formulas if key in needed]

    def dependents(self, column: UUID) -> list[UUID]:
        """Формулы, которые читают колонку прямо или через другие формулы."""
        found: set[UUID] = set()
        for key, formula in self.formulas.items():
            if column in formula.references or found & formula.references:
                found.add(key)
        return [key for key in self.formulas if key in found]


class FormulaService:
    """Проверка и вычисление формул без доступа к хранилищу или внешней среде."""

    @staticmethod
    def compile(
        expression: str, result_type: ColumnType, sources: _Sources, *, bound: bool = False
    ) -> CompiledFormula:
        if len(expression) > _MAX_LENGTH:
            raise ClientError(f"Сократите формулу до {_MAX_LENGTH} символов")
        if result_type == ColumnType.DICTIONARY:
            raise ClientError("Формула не может возвращать значение справочника")
        root = _Parser(expression, sources, bound=bound).parse()
        pending = [(root, 1)]
        count = 0
        references: set[UUID] = set()
        aggregates: set[AggregateKey] = set()
        calls = 0
        while pending:
            node, depth = pending.pop()
            count += 1
            if depth > _MAX_DEPTH or count > _MAX_NODES:
                raise ClientError(_COMPLEXITY_ERROR)
            if node.reference is not None:
                references.add(node.reference)
            if node.aggregate is not None:
                aggregates.add(node.aggregate)
                calls += 1
                if calls > _MAX_AGGREGATES:
                    raise ClientError(f"Используйте не более {_MAX_AGGREGATES} агрегатов в одной формуле")
            pending.extend((arg, depth + 1) for arg in node.args)
        if root.type is not None and root.type != result_type:
            if not (root.type == ColumnType.INTEGER and result_type == ColumnType.DECIMAL):
                raise ClientError("Формула возвращает значение, несовместимое с выбранным типом")
        canonical = _render(root)
        if canonical is None:
            raise ClientError(f"Сократите формулу: запись с UUID должна занимать не более {_MAX_LENGTH} символов")
        return CompiledFormula(
            canonical,
            frozenset(references),
            frozenset(aggregates),
            root,
            result_type,
            {ref: sources[ref] for ref in references},
        )

    @staticmethod
    def aggregate(key: AggregateKey, values: Iterable[CellValue]) -> AggregateResult:
        """Сворачивает значения колонки. Пустые ячейки не входят в набор, списки справочника раскрываются."""
        items: list[CellValue] = []
        for value in values:
            if isinstance(value, list):
                items.extend(value)
            elif value is not None:
                items.append(value)
        function = key.function
        if function == "count":
            return len(items), None
        if function == "count_true":
            return sum(1 for item in items if item is True), None
        if function == "count_distinct":
            return len(set(items)), None
        if function == "sum" and not items:
            return 0, None
        if not items:
            return None, ("empty", f"Нет значений в колонке «{key.title}» для {function}")
        try:
            return FormulaService._fold(key, items), None
        except ClientError as exc:
            return None, ("error", exc.detail)

    @staticmethod
    def _fold(key: AggregateKey, items: list[CellValue]) -> CellValue:
        if key.function == "join":
            text = (key.separator or "").join(str(item) for item in items)
            if len(text) > _MAX_JOIN_LENGTH:
                raise ClientError(f"Результат join длиннее {_MAX_JOIN_LENGTH} символов. Примените фильтр")
            return text
        if key.function in {"min", "max"}:
            # Строки сравниваются по кодовым точкам с учётом регистра, даты и время имеют фиксированную ширину.
            return (min if key.function == "min" else max)(items)  # type: ignore[type-var]
        numbers = [_number(item) for item in items]
        total = sum(numbers)
        if key.function == "avg":
            return _finite(total / len(numbers))
        return _finite(total)

    @staticmethod
    def plan(items: Sequence[tuple[UUID, str, CompiledFormula]]) -> FormulaPlan:
        """Строит порядок вычисления и отклоняет цикл, длинную цепочку и агрегат над агрегатом."""
        if len(items) > MAX_FORMULAS:
            raise ClientError(f"В таблице может быть не более {MAX_FORMULAS} формул. Удалите ненужные формулы")
        known = {key: (title, formula) for key, title, formula in items}
        order: list[UUID] = []
        state: dict[UUID, int] = {}
        stack: list[UUID] = []

        def visit(key: UUID) -> None:
            if state.get(key) == 2:
                return
            if state.get(key) == 1:
                cycle = stack[stack.index(key) :] + [key]
                chain = " → ".join(f"«{known[item][0]}»" for item in cycle)
                raise ClientError(f"Цикл формул: {chain}. Уберите одну из ссылок")
            state[key] = 1
            stack.append(key)
            for ref in sorted(known[key][1].references & known.keys(), key=str):
                visit(ref)
            stack.pop()
            state[key] = 2
            order.append(key)

        for key, _, _ in items:
            visit(key)
        depth: dict[UUID, int] = {}
        aggregated: set[UUID] = set()
        joined: set[UUID] = set()
        for key in order:
            title, formula = known[key]
            sources = formula.references & known.keys()
            depth[key] = 1 + max((depth[ref] for ref in sources), default=0)
            if depth[key] > MAX_CHAIN:
                raise ClientError(f"Цепочка формул до «{title}» длиннее {MAX_CHAIN}. Объедините промежуточные формулы")
            for aggregate in formula.aggregates:
                if aggregate.reference in aggregated:
                    raise ClientError(
                        f"Агрегат в формуле «{title}» нельзя считать по колонке «{known[aggregate.reference][0]}», "
                        "которая сама зависит от агрегата"
                    )
            if formula.aggregates or sources & aggregated:
                aggregated.add(key)
            if any(item.function == "join" for item in formula.aggregates) or sources & joined:
                joined.add(key)
        return FormulaPlan(
            {key: known[key][1] for key in order},
            {key: known[key][0] for key in order},
            frozenset(aggregated),
            frozenset(joined),
        )
