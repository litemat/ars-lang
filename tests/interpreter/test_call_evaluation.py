import asyncio

import pytest

from ars.ast import Node
from ars.interpreter import Interpreter, NotCallableError, UnsupportedNodeError
from ars.lexer import Lexer
from ars.parser import Parser
from ars.runtime.callables import BuiltinFunction
from ars.runtime.scope import Scope, UndefinedNameError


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


def test_call_evaluates_callee_then_arguments_then_invokes() -> None:
    events: list[tuple[str, object]] = []

    async def target(arguments: tuple[object, ...]) -> object:
        events.append(("target", arguments))
        return "done"

    target_function = BuiltinFunction("target", target)

    async def factory(arguments: tuple[object, ...]) -> object:
        events.append(("factory", arguments))
        return target_function

    scope = Scope()
    scope.define("factory", BuiltinFunction("factory", factory))
    interpreter = Interpreter(output=lambda line: events.append(("output", line)))

    result = evaluate_source(
        'factory()(print("argument"))',
        interpreter=interpreter,
        scope=scope,
    )

    assert result == "done"
    assert events == [
        ("factory", ()),
        ("output", "argument"),
        ("target", (None,)),
    ]


def test_positional_arguments_evaluate_left_to_right_as_tuple() -> None:
    events: list[tuple[str, object]] = []

    async def capture(arguments: tuple[object, ...]) -> object:
        events.append(("invoke", arguments))
        return len(arguments)

    scope = Scope()
    scope.define("capture", BuiltinFunction("capture", capture))
    interpreter = Interpreter(output=lambda line: events.append(("output", line)))

    result = evaluate_source(
        'capture(print("first"), print("second"), print("third"))',
        interpreter=interpreter,
        scope=scope,
    )

    assert result == 3
    assert events == [
        ("output", "first"),
        ("output", "second"),
        ("output", "third"),
        ("invoke", (None, None, None)),
    ]
    assert isinstance(events[-1][1], tuple)


def test_argument_failure_stops_remaining_arguments_and_invocation() -> None:
    events: list[tuple[str, object]] = []

    async def capture(arguments: tuple[object, ...]) -> object:
        events.append(("invoke", arguments))
        return None

    scope = Scope()
    scope.define("capture", BuiltinFunction("capture", capture))
    interpreter = Interpreter(output=lambda line: events.append(("output", line)))

    with pytest.raises(UndefinedNameError):
        evaluate_source(
            'capture(print("first"), missing, print("third"))',
            interpreter=interpreter,
            scope=scope,
        )

    assert events == [("output", "first")]


def test_missing_callee_propagates_undefined_name_before_arguments() -> None:
    lines: list[str] = []

    with pytest.raises(UndefinedNameError):
        evaluate_source('missing(print("argument"))', interpreter=Interpreter(output=lines.append))

    assert lines == []


def test_non_callable_runtime_value_raises_focused_error() -> None:
    with pytest.raises(NotCallableError) as raised:
        evaluate_source("value: 10\nvalue()")

    assert raised.value.value_type is int
    assert "int" in str(raised.value)
    assert "0x" not in str(raised.value)


def test_non_callable_is_rejected_after_argument_evaluation() -> None:
    lines: list[str] = []

    with pytest.raises(NotCallableError):
        evaluate_source(
            'value: 10\nvalue(print("argument"))',
            interpreter=Interpreter(output=lines.append),
        )

    assert lines == ["argument"]


def test_plain_python_callable_does_not_cross_ars_callable_boundary() -> None:
    scope = Scope()
    scope.define("host_function", lambda: "called")

    with pytest.raises(NotCallableError) as raised:
        evaluate_source("host_function()", scope=scope)

    assert raised.value.value_type.__name__ == "function"


def test_lexical_binding_shadows_builtin_print() -> None:
    lines: list[str] = []

    with pytest.raises(NotCallableError):
        evaluate_source(
            'print: 10\nprint("hello")',
            interpreter=Interpreter(output=lines.append),
        )

    assert lines == []


def test_parent_lexical_binding_also_shadows_builtin_print() -> None:
    parent = Scope()
    parent.define("print", 10)

    with pytest.raises(NotCallableError):
        evaluate_source('print("hello")', scope=parent.child())


def test_builtin_registry_does_not_mutate_injected_global_scope() -> None:
    scope = Scope()
    interpreter = Interpreter(global_scope=scope, output=lambda line: None)

    result = evaluate_source("print", interpreter=interpreter)

    assert isinstance(result, BuiltinFunction)
    assert result.name == "print"
    with pytest.raises(UndefinedNameError):
        scope.get("print")


def test_member_call_still_fails_at_unsupported_member_callee() -> None:
    with pytest.raises(UnsupportedNodeError) as raised:
        evaluate_source("target.ping()")

    assert raised.value.node_type.__name__ == "MemberExpression"
