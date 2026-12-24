import json
import math
import operator
import re
from calendar import monthrange
from collections import Counter
from collections.abc import Iterator, Mapping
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

_MAX_LENGTH = 32768
_MAX_NODES = 256
_MAX_DEPTH = 32
_SYNTAX_ERROR = "Не удалось разобрать выражение формулы. Проверьте синтаксис"
_COMPLEXITY_ERROR = "Упростите формулу: допускается не более 256 узлов и 32 уровней вложенности"
_NUMERIC = {ColumnType.INTEGER, ColumnType.DECIMAL}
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
        if token not in {"col", "col_id", "date", "is_empty", "ifelse", "add_months"}:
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
        }
        if len(args) not in lengths[function]:
            raise ClientError("Проверьте количество аргументов функции " + function)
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
    node: _Expression, values: Mapping[UUID, CellValue], sources: _Sources
) -> tuple[CellValue, _Issue | None]:
    if node.reference is not None:
        value = values.get(node.reference)
        if value is None:
            return None, ("empty", f"Не заполнена колонка «{sources[node.reference][0]}»")
        return value, None
    if node.kind in {"literal", "date"}:
        constant = node.constant
        if isinstance(constant, int | float) and not isinstance(constant, bool):
            return _finite(constant), None
        return constant, None
    first, issue = _evaluate(node.args[0], values, sources)
    if node.kind == "is_empty":
        return first is None, None
    if first is None:
        return None, issue
    if node.kind == "ifelse":
        return _evaluate(node.args[1] if first else node.args[2], values, sources)
    if len(node.args) == 1:
        number = _number(first)
        return _finite(number if node.kind == "+" else -number), None
    second, issue = _evaluate(node.args[1], values, sources)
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
    _root: _Expression
    _result_type: ColumnType
    _sources: _Sources

    def render(self, sources: _Sources) -> str:
        duplicates = {title for title, count in Counter(title for title, _ in sources.values()).items() if count > 1}
        return _render(self._root, sources, duplicates) or self.expression

    def evaluate(self, values: Mapping[UUID, CellValue]) -> tuple[CellValue, _Issue | None]:
        try:
            value, issue = _evaluate(self._root, values, self._sources)
            if value is not None and self._result_type == ColumnType.DECIMAL:
                value = _finite(float(_number(value)))
            return value, issue
        except ClientError as exc:
            return None, ("error", exc.detail)
        except TypeError, ValueError, OverflowError:
            return None, ("error", "Не удалось вычислить формулу по исходным значениям")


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
        while pending:
            node, depth = pending.pop()
            count += 1
            if depth > _MAX_DEPTH or count > _MAX_NODES:
                raise ClientError(_COMPLEXITY_ERROR)
            if node.reference is not None:
                references.add(node.reference)
            pending.extend((arg, depth + 1) for arg in node.args)
        if root.type is not None and root.type != result_type:
            if not (root.type == ColumnType.INTEGER and result_type == ColumnType.DECIMAL):
                raise ClientError("Формула возвращает значение, несовместимое с выбранным типом")
        canonical = _render(root)
        if canonical is None:
            raise ClientError(f"Сократите формулу: запись с UUID должна занимать не более {_MAX_LENGTH} символов")
        return CompiledFormula(
            canonical, frozenset(references), root, result_type, {ref: sources[ref] for ref in references}
        )
