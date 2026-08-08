import asyncio

import pytest

from ars.ast import (
    Block,
    CallExpression,
    Identifier,
    IfStatement,
    MemberExpression,
    Node,
)
from ars.interpreter import Interpreter, InterpreterError, UnsupportedNodeError
from ars.runtime.scope import Scope, UndefinedNameError


def unsupported_call() -> CallExpression:
    return CallExpression(
        line=1,
        column=1,
        callee=Identifier(line=1, column=1, name="print"),
        arguments=(),
    )


def test_interpreter_has_fresh_root_global_scope() -> None:
    interpreter = Interpreter()

    assert isinstance(interpreter.global_scope, Scope)
    assert interpreter.global_scope.parent is None


def test_interpreter_instances_have_isolated_global_scopes() -> None:
    first = Interpreter()
    second = Interpreter()
    first.global_scope.define("value", 1)

    assert first.global_scope is not second.global_scope
    with pytest.raises(UndefinedNameError):
        second.global_scope.get("value")


def test_interpreter_uses_injected_global_scope_by_identity() -> None:
    scope = Scope()

    interpreter = Interpreter(global_scope=scope)

    assert interpreter.global_scope is scope


def test_evaluate_is_awaitable_and_rejects_unsupported_node() -> None:
    async def evaluate() -> None:
        with pytest.raises(UnsupportedNodeError):
            await Interpreter().evaluate(unsupported_call())

    asyncio.run(evaluate())


@pytest.mark.parametrize(
    "node",
    [
        unsupported_call(),
        MemberExpression(
            line=1,
            column=1,
            object=Identifier(line=1, column=1, name="response"),
            member="code",
        ),
        Block(line=1, column=1, statements=()),
        IfStatement(
            line=1,
            column=1,
            condition=Identifier(line=1, column=4, name="ready"),
            then_block=Block(line=2, column=1, statements=()),
        ),
    ],
)
def test_production_ast_semantics_remain_unsupported(node: Node) -> None:
    async def evaluate() -> None:
        with pytest.raises(UnsupportedNodeError):
            await Interpreter().evaluate(node)

    asyncio.run(evaluate())


def test_unsupported_error_identifies_ast_class() -> None:
    async def evaluate() -> UnsupportedNodeError:
        with pytest.raises(UnsupportedNodeError) as raised:
            await Interpreter().evaluate(unsupported_call())
        return raised.value

    error = asyncio.run(evaluate())

    assert isinstance(error, InterpreterError)
    assert error.node_type is CallExpression
    assert "CallExpression" in str(error)


def test_explicit_scope_does_not_replace_global_scope() -> None:
    global_scope = Scope()
    child = global_scope.child()
    interpreter = Interpreter(global_scope=global_scope)

    async def evaluate() -> None:
        with pytest.raises(UnsupportedNodeError):
            await interpreter.evaluate(unsupported_call(), scope=child)

    asyncio.run(evaluate())

    assert interpreter.global_scope is global_scope
