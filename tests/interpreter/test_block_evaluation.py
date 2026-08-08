import asyncio

import pytest

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    Block,
    ExpressionStatement,
    Identifier,
    NumberLiteral,
)
from ars.interpreter import Interpreter
from ars.runtime.scope import Scope, UndefinedNameError


def number(value: int, line: int = 1) -> NumberLiteral:
    return NumberLiteral(line=line, column=1, value=value)


def evaluate_block(
    block: Block,
    *,
    interpreter: Interpreter | None = None,
    scope: Scope | None = None,
) -> object:
    active_interpreter = Interpreter() if interpreter is None else interpreter
    return asyncio.run(active_interpreter.evaluate(block, scope=scope))


def test_manually_created_empty_block_returns_null() -> None:
    block = Block(line=1, column=1, statements=())

    assert evaluate_block(block) is None


def test_one_statement_block_returns_statement_result() -> None:
    block = Block(
        line=1,
        column=1,
        statements=(
            ExpressionStatement(
                line=1,
                column=1,
                expression=number(42),
            ),
        ),
    )

    assert evaluate_block(block) == 42


def test_block_executes_statements_sequentially_and_returns_last_result() -> None:
    scope = Scope()
    block = Block(
        line=1,
        column=1,
        statements=(
            AssignmentStatement(
                line=1,
                column=1,
                name="a",
                value=number(1),
            ),
            AssignmentStatement(
                line=2,
                column=1,
                name="b",
                value=BinaryExpression(
                    line=2,
                    column=4,
                    left=Identifier(line=2, column=4, name="a"),
                    operator=BinaryOperator.ADD,
                    right=number(1, line=2),
                ),
            ),
            ExpressionStatement(
                line=3,
                column=1,
                expression=Identifier(line=3, column=1, name="b"),
            ),
        ),
    )

    result = evaluate_block(block, scope=scope)

    assert result == 2
    assert scope.get("a") == 1
    assert scope.get("b") == 2


def test_block_uses_exact_supplied_scope_without_creating_child() -> None:
    global_scope = Scope()
    active_scope = global_scope.child()
    interpreter = Interpreter(global_scope=global_scope)
    block = Block(
        line=1,
        column=1,
        statements=(
            AssignmentStatement(
                line=1,
                column=1,
                name="created",
                value=number(42),
            ),
        ),
    )

    result = evaluate_block(
        block,
        interpreter=interpreter,
        scope=active_scope,
    )

    assert result == 42
    assert active_scope.get("created") == 42
    with pytest.raises(UndefinedNameError):
        global_scope.get("created")


def test_block_error_stops_later_statements() -> None:
    scope = Scope()
    block = Block(
        line=1,
        column=1,
        statements=(
            AssignmentStatement(
                line=1,
                column=1,
                name="before",
                value=number(1),
            ),
            ExpressionStatement(
                line=2,
                column=1,
                expression=Identifier(line=2, column=1, name="missing"),
            ),
            AssignmentStatement(
                line=3,
                column=1,
                name="after",
                value=number(2, line=3),
            ),
        ),
    )

    with pytest.raises(UndefinedNameError):
        evaluate_block(block, scope=scope)

    assert scope.get("before") == 1
    with pytest.raises(UndefinedNameError):
        scope.get("after")
