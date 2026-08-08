import asyncio

import pytest

from ars.ast import BinaryOperator, Node
from ars.interpreter import (
    DivisionByZeroError,
    EvaluationError,
    Interpreter,
    InvalidOperandError,
    UnsupportedNodeError,
    UnsupportedOperatorError,
)
from ars.lexer import Lexer
from ars.parser import Parser
from ars.runtime.scope import (
    ConstantReassignmentError,
    DuplicateBindingError,
    Scope,
    UndefinedNameError,
)
from ars.runtime.values import DurationValue, PercentageValue, RangeValue


def parse_program(source: str) -> Node:
    return Parser(Lexer(source).tokenize()).parse_program()


def evaluate_node(
    node: Node,
    *,
    interpreter: Interpreter | None = None,
    scope: Scope | None = None,
) -> object:
    active_interpreter = Interpreter() if interpreter is None else interpreter
    return asyncio.run(active_interpreter.evaluate(node, scope=scope))


def evaluate_source(
    source: str,
    *,
    interpreter: Interpreter | None = None,
    scope: Scope | None = None,
) -> object:
    return evaluate_node(
        parse_program(source),
        interpreter=interpreter,
        scope=scope,
    )


@pytest.mark.parametrize(
    ("source", "expected", "expected_type"),
    [
        ("10", 10, int),
        ("3.5", 3.5, float),
        ('"hello\\nworld"', "hello\nworld", str),
        ("true", True, bool),
        ("false", False, bool),
        ("null", None, type(None)),
        ("3s", DurationValue("3s"), DurationValue),
        ("92.5%", PercentageValue("92.5%"), PercentageValue),
    ],
)
def test_scalar_literals_evaluate_to_runtime_values(
    source: str,
    expected: object,
    expected_type: type[object],
) -> None:
    result = evaluate_source(source)

    assert result == expected
    assert type(result) is expected_type


def test_identifier_resolves_local_binding() -> None:
    scope = Scope()
    scope.define("value", 10)

    assert evaluate_source("value", scope=scope) == 10


def test_identifier_resolves_parent_from_explicit_child_scope() -> None:
    parent = Scope()
    parent.define("value", 10)

    assert evaluate_source("value", scope=parent.child()) == 10


def test_undefined_identifier_propagates_scope_error() -> None:
    with pytest.raises(UndefinedNameError):
        evaluate_source("missing")


def test_assignment_defines_missing_mutable_name_and_returns_value() -> None:
    scope = Scope()

    result = evaluate_source("value: 10", scope=scope)

    assert result == 10
    assert scope.get("value") == 10
    assert scope.resolve_binding("value").constant is False


def test_assignment_rebinds_existing_mutable_name() -> None:
    scope = Scope()

    result = evaluate_source("value: 10\nvalue: 20", scope=scope)

    assert result == 20
    assert scope.get("value") == 20


def test_assignment_rebinds_nearest_parent_name() -> None:
    parent = Scope()
    parent.define("value", 1)
    child = parent.child()

    result = evaluate_source("value: 2", scope=child)

    assert result == 2
    assert parent.get("value") == 2
    assert child.get("value") == 2


def test_missing_assignment_name_is_defined_in_active_child_only() -> None:
    parent = Scope()
    child = parent.child()

    evaluate_source("value: 2", scope=child)

    assert child.get("value") == 2
    with pytest.raises(UndefinedNameError):
        parent.get("value")


def test_constant_declaration_defines_local_constant_and_returns_value() -> None:
    scope = Scope()

    result = evaluate_source("#limit: 10", scope=scope)

    assert result == 10
    assert scope.get("limit") == 10
    assert scope.resolve_binding("limit").constant is True


def test_assignment_cannot_rebind_constant() -> None:
    with pytest.raises(ConstantReassignmentError):
        evaluate_source("#limit: 10\nlimit: 20")


def test_duplicate_local_constant_declaration_fails() -> None:
    with pytest.raises(DuplicateBindingError):
        evaluate_source("#limit: 10\n#limit: 20")


def test_constant_declaration_is_local_even_when_parent_has_name() -> None:
    parent = Scope()
    parent.define("limit", 1)
    child = parent.child()

    evaluate_source("#limit: 10", scope=child)

    assert parent.get("limit") == 1
    assert child.get("limit") == 10
    assert child.resolve_binding("limit").constant is True


def test_empty_program_returns_null_runtime_value() -> None:
    assert evaluate_source("") is None


def test_program_executes_sequentially_and_returns_last_statement_value() -> None:
    scope = Scope()

    result = evaluate_source("a: 1\nb: a + 1\nc: b + 1", scope=scope)

    assert result == 3
    assert scope.get("a") == 1
    assert scope.get("b") == 2
    assert scope.get("c") == 3


def test_all_recursive_evaluation_uses_explicit_active_scope() -> None:
    global_scope = Scope()
    child = global_scope.child()
    child.define("base", 10)
    interpreter = Interpreter(global_scope=global_scope)

    result = evaluate_source(
        "value: base + 1\nresult: value + 1",
        interpreter=interpreter,
        scope=child,
    )

    assert result == 12
    assert child.get("value") == 11
    assert child.get("result") == 12
    with pytest.raises(UndefinedNameError):
        global_scope.get("value")


@pytest.mark.parametrize(
    ("source", "expected", "expected_type"),
    [
        ("1 + 2", 3, int),
        ("10 - 3", 7, int),
        ("2 * 5", 10, int),
        ("10 / 2", 5.0, float),
        ("10 % 3", 1, int),
        ("1 + 2 * 3", 7, int),
        ("1 + 2.5", 3.5, float),
    ],
)
def test_numeric_arithmetic(
    source: str,
    expected: int | float,
    expected_type: type[int] | type[float],
) -> None:
    result = evaluate_source(source)

    assert result == expected
    assert type(result) is expected_type


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("-10", -10),
        ("+10", 10),
        ("not true", False),
        ("not false", True),
        ("- -10", 10),
    ],
)
def test_unary_operators(source: str, expected: object) -> None:
    assert evaluate_source(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        '+"hello"',
        '-"hello"',
        "not 1",
        "true + 1",
        '"a" + "b"',
        '"hello" - true',
    ],
)
def test_invalid_arithmetic_and_unary_operands_are_focused(source: str) -> None:
    with pytest.raises(InvalidOperandError) as raised:
        evaluate_source(source)

    assert isinstance(raised.value, EvaluationError)
    assert raised.value.operand_types


@pytest.mark.parametrize(
    ("source", "operator"),
    [
        ("10 / 0", BinaryOperator.DIVIDE),
        ("10 % 0", BinaryOperator.MODULO),
        ("10 / 0.0", BinaryOperator.DIVIDE),
    ],
)
def test_division_and_modulo_by_zero_use_focused_error(
    source: str,
    operator: BinaryOperator,
) -> None:
    with pytest.raises(DivisionByZeroError) as raised:
        evaluate_source(source)

    assert isinstance(raised.value, EvaluationError)
    assert raised.value.operator is operator


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("10 = 10", True),
        ("10 != 20", True),
        ("null = null", True),
        ("false = false", True),
        ("true = 1", False),
        ("1 = 1.0", True),
        ('"a" = "a"', True),
        ("3s = 3s", True),
        ("1 < 2", True),
        ("1 <= 1", True),
        ("2 > 1", True),
        ("2 >= 2", True),
        ("1 + 1 >= 2 * 1", True),
    ],
)
def test_equality_and_numeric_ordering(source: str, expected: bool) -> None:
    result = evaluate_source(source)

    assert result is expected


@pytest.mark.parametrize("source", ['"a" < "b"', "true >= 1"])
def test_non_numeric_ordering_is_invalid(source: str) -> None:
    with pytest.raises(InvalidOperandError):
        evaluate_source(source)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("false and missing_name", False),
        ("true or missing_name", True),
        ("true and false", False),
        ("false or true", True),
    ],
)
def test_logical_operators_short_circuit_and_return_bool(
    source: str,
    expected: bool,
) -> None:
    assert evaluate_source(source) is expected


@pytest.mark.parametrize("source", ["true and missing_name", "false or missing_name"])
def test_logical_rhs_is_evaluated_when_required(source: str) -> None:
    with pytest.raises(UndefinedNameError):
        evaluate_source(source)


@pytest.mark.parametrize("source", ["1 and true", "true and 1", "0 or false"])
def test_logical_operators_require_boolean_operands(source: str) -> None:
    with pytest.raises(InvalidOperandError):
        evaluate_source(source)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("false ?? true", False),
        ("0 ?? 10", 0),
        ('"" ?? "fallback"', ""),
        ("null ?? 10", 10),
        ("10 ?? missing_name", 10),
    ],
)
def test_null_coalescing_is_null_only_and_lazy(
    source: str,
    expected: object,
) -> None:
    assert evaluate_source(source) == expected


def test_null_coalescing_evaluates_required_fallback() -> None:
    with pytest.raises(UndefinedNameError):
        evaluate_source("null ?? missing_name")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("1..10", RangeValue(start=1, end=10, step=None)),
        ("1..10 by 2", RangeValue(start=1, end=10, step=2)),
        ("1 + 1..10 by 1 + 1", RangeValue(start=2, end=10, step=2)),
        ("1..10 by 0", RangeValue(start=1, end=10, step=0)),
    ],
)
def test_range_expression_creates_unexpanded_inclusive_value(
    source: str,
    expected: RangeValue,
) -> None:
    result = evaluate_source(source)

    assert result == expected
    assert type(result) is RangeValue
    assert not isinstance(result, (range, list))


@pytest.mark.parametrize(
    ("source", "operator"),
    [
        ("missing is other", BinaryOperator.IS),
        ("1 in 1..3", BinaryOperator.IN),
    ],
)
def test_undefined_is_and_in_semantics_are_explicitly_unsupported(
    source: str,
    operator: BinaryOperator,
) -> None:
    with pytest.raises(UnsupportedOperatorError) as raised:
        evaluate_source(source)

    assert raised.value.operator is operator


def test_expression_statement_returns_expression_result() -> None:
    assert evaluate_source("1 + 2") == 3


def test_program_stops_at_unsupported_member_call_without_skipping_it() -> None:
    interpreter = Interpreter()

    with pytest.raises(UnsupportedNodeError) as raised:
        evaluate_source(
            "value: 1\ntarget.ping()\nafter: 2",
            interpreter=interpreter,
        )

    assert raised.value.node_type.__name__ == "MemberExpression"
    assert interpreter.global_scope.get("value") == 1
    with pytest.raises(UndefinedNameError):
        interpreter.global_scope.get("after")


def test_parsed_if_statement_remains_unsupported() -> None:
    with pytest.raises(UnsupportedNodeError) as raised:
        evaluate_source("if true:\n    value: 1")

    assert raised.value.node_type.__name__ == "IfStatement"


def test_full_lexer_parser_interpreter_program_integration() -> None:
    source = (
        "#limit: 10\n"
        "\n"
        "value: 5\n"
        "result: value * 2\n"
        "healthy: result = limit\n"
        "selected: null ?? 42\n"
        "ports: 1..10 by 2\n"
        "\n"
        "result = limit"
    )
    interpreter = Interpreter()

    result = evaluate_source(source, interpreter=interpreter)
    scope = interpreter.global_scope

    assert result is True
    assert scope.get("limit") == 10
    assert scope.resolve_binding("limit").constant is True
    assert scope.get("value") == 5
    assert scope.get("result") == 10
    assert scope.get("healthy") is True
    assert scope.get("selected") == 42
    assert scope.get("ports") == RangeValue(start=1, end=10, step=2)
