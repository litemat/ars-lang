import asyncio

import pytest

from ars.ast import Node
from ars.interpreter import Interpreter, InvalidOperandError, UnsupportedNodeError
from ars.lexer import Lexer
from ars.parser import Parser
from ars.runtime.callables import BuiltinFunction
from ars.runtime.scope import ConstantReassignmentError, Scope, UndefinedNameError


def parse_program(source: str) -> Node:
    return Parser(Lexer(source).tokenize()).parse_program()


def evaluate_source(
    source: str,
    *,
    interpreter: Interpreter | None = None,
    scope: Scope | None = None,
) -> object:
    active_interpreter = Interpreter() if interpreter is None else interpreter
    return asyncio.run(
        active_interpreter.evaluate(parse_program(source), scope=scope)
    )


def test_true_if_executes_then_block() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'if true:\n    print("yes")',
        interpreter=Interpreter(output=lines.append),
    )

    assert result is None
    assert lines == ["yes"]


def test_false_if_without_else_returns_null_and_executes_nothing() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'if false:\n    print("no")',
        interpreter=Interpreter(output=lines.append),
    )

    assert result is None
    assert lines == []


def test_false_if_executes_else_only() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'if false:\n    print("wrong")\nelse:\n    print("right")',
        interpreter=Interpreter(output=lines.append),
    )

    assert result is None
    assert lines == ["right"]


def test_true_if_skips_elif_condition_and_else_body() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'if true:\n    print("right")\nelif missing_name:\n    print("wrong")\nelse:\n    missing_body',
        interpreter=Interpreter(output=lines.append),
    )

    assert result is None
    assert lines == ["right"]


def test_first_true_elif_wins_and_skips_later_condition() -> None:
    lines: list[str] = []
    source = (
        'if false:\n    print("if")\n'
        'elif true:\n    print("first")\n'
        'elif missing_name:\n    print("second")\n'
        'else:\n    print("else")'
    )

    result = evaluate_source(source, interpreter=Interpreter(output=lines.append))

    assert result is None
    assert lines == ["first"]


def test_else_executes_only_after_all_conditions_are_false() -> None:
    lines: list[str] = []
    source = (
        'if false:\n    print("if")\n'
        'elif false:\n    print("first")\n'
        'elif false:\n    print("second")\n'
        'else:\n    print("else")'
    )

    evaluate_source(source, interpreter=Interpreter(output=lines.append))

    assert lines == ["else"]


@pytest.mark.parametrize("condition", ["1", '"hello"', "null", "1..10"])
def test_if_condition_requires_exact_boolean(condition: str) -> None:
    lines: list[str] = []

    with pytest.raises(InvalidOperandError) as raised:
        evaluate_source(
            f'if {condition}:\n    print("body")',
            interpreter=Interpreter(output=lines.append),
        )

    assert raised.value.operator == "if condition"
    assert lines == []


def test_elif_condition_uses_same_strict_boolean_policy() -> None:
    with pytest.raises(InvalidOperandError) as raised:
        evaluate_source("if false:\n    1\nelif 10:\n    2")

    assert raised.value.operator == "elif condition"


def test_comparison_and_logical_conditions_use_existing_semantics() -> None:
    lines: list[str] = []
    source = (
        "value: 10\n"
        "ready: true\n"
        "connected: true\n"
        "if value = 10 and ready and connected:\n"
        '    print("yes")'
    )

    evaluate_source(source, interpreter=Interpreter(output=lines.append))

    assert lines == ["yes"]


def test_reached_condition_is_evaluated_exactly_once() -> None:
    calls: list[tuple[object, ...]] = []

    async def condition(arguments: tuple[object, ...]) -> object:
        calls.append(arguments)
        return True

    scope = Scope()
    scope.define("condition", BuiltinFunction("condition", condition))

    result = evaluate_source(
        "if condition():\n    42",
        scope=scope,
    )

    assert result == 42
    assert calls == [()]


def test_call_condition_result_is_validated_after_call_side_effect() -> None:
    lines: list[str] = []

    with pytest.raises(InvalidOperandError):
        evaluate_source(
            'if print("condition"):\n    print("body")',
            interpreter=Interpreter(output=lines.append),
        )

    assert lines == ["condition"]


def test_condition_error_propagates_without_running_else() -> None:
    lines: list[str] = []

    with pytest.raises(UndefinedNameError):
        evaluate_source(
            'if missing_name:\n    print("if")\nelse:\n    print("else")',
            interpreter=Interpreter(output=lines.append),
        )

    assert lines == []


def test_selected_body_error_propagates_without_running_else() -> None:
    lines: list[str] = []

    with pytest.raises(UndefinedNameError):
        evaluate_source(
            'if true:\n    missing_name\nelse:\n    print("else")',
            interpreter=Interpreter(output=lines.append),
        )

    assert lines == []


def test_assignment_inside_if_mutates_same_active_scope() -> None:
    lines: list[str] = []
    interpreter = Interpreter(output=lines.append)

    result = evaluate_source(
        'value: 1\nif true:\n    value: 2\nprint(value)',
        interpreter=interpreter,
    )

    assert result is None
    assert lines == ["2"]
    assert interpreter.global_scope.get("value") == 2


def test_new_binding_and_constant_inside_if_remain_in_active_scope() -> None:
    lines: list[str] = []
    interpreter = Interpreter(output=lines.append)
    source = (
        "if true:\n"
        "    created: 42\n"
        "    #limit: 10\n"
        "print(created, limit)"
    )

    evaluate_source(source, interpreter=interpreter)

    assert lines == ["42 10"]
    assert interpreter.global_scope.get("created") == 42
    assert interpreter.global_scope.get("limit") == 10
    assert interpreter.global_scope.resolve_binding("limit").constant is True


def test_constant_reassignment_error_propagates_from_selected_branch() -> None:
    with pytest.raises(ConstantReassignmentError):
        evaluate_source("#limit: 10\nif true:\n    limit: 20")


def test_nested_if_executes_naturally() -> None:
    lines: list[str] = []

    evaluate_source(
        'if true:\n    if true:\n        print("nested")',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["nested"]


def test_nested_inner_else_executes_naturally() -> None:
    lines: list[str] = []

    evaluate_source(
        'if true:\n    if false:\n        print("wrong")\n    else:\n        print("right")',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["right"]


def test_outer_else_obeys_parser_owned_structure() -> None:
    lines: list[str] = []

    evaluate_source(
        'if false:\n    if true:\n        print("wrong")\nelse:\n    print("outer")',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["outer"]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("if true:\n    42", 42),
        ("if false:\n    42", None),
        ("if false:\n    1\nelif true:\n    2", 2),
        ("if false:\n    1\nelse:\n    3", 3),
    ],
)
def test_if_returns_selected_block_result_or_null(
    source: str,
    expected: object,
) -> None:
    assert evaluate_source(source) == expected


def test_program_continues_after_completed_if() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'if true:\n    print("if")\n\nprint("after")',
        interpreter=Interpreter(output=lines.append),
    )

    assert result is None
    assert lines == ["if", "after"]


def test_unselected_member_body_is_not_evaluated() -> None:
    lines: list[str] = []

    evaluate_source(
        'if false:\n    target.ping()\nelse:\n    print("safe")',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["safe"]


def test_selected_member_body_remains_unsupported() -> None:
    with pytest.raises(UnsupportedNodeError) as raised:
        evaluate_source("if true:\n    target.ping()")

    assert raised.value.node_type.__name__ == "MemberExpression"
