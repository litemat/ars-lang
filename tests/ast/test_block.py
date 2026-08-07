from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    AssignmentStatement,
    Block,
    Expression,
    Node,
    NumberLiteral,
    Statement,
)
from ars.tokens import Token, TokenType


def assignment(name: str, line: int) -> AssignmentStatement:
    return AssignmentStatement(
        line=line,
        column=5,
        name=name,
        value=NumberLiteral(line=line, column=8, value=line),
    )


def block() -> Block:
    return Block(
        line=2,
        column=1,
        statements=(assignment("first", 2), assignment("second", 3)),
    )


def test_block_retains_position_statements_and_node_hierarchy() -> None:
    node = block()

    assert (node.line, node.column) == (2, 1)
    assert tuple(statement.name for statement in node.statements) == (
        "first",
        "second",
    )
    assert isinstance(node, Node)
    assert not isinstance(node, Statement)
    assert not isinstance(node, Expression)


def test_block_statements_are_an_ordered_immutable_tuple() -> None:
    node = block()

    assert isinstance(node.statements, tuple)
    assert node.statements == (assignment("first", 2), assignment("second", 3))


def test_block_has_structural_equality() -> None:
    assert block() == block()
    assert block() != Block(
        line=2,
        column=1,
        statements=(assignment("second", 3), assignment("first", 2)),
    )


def test_block_is_passive_ars_syntax_data() -> None:
    node = block()

    assert not hasattr(node, "token")
    assert not hasattr(node, "execute")
    assert not hasattr(node, "scope")
    assert not hasattr(node, "parent")
    assert not isinstance(node.statements[0], (Token, TokenType))


@pytest.mark.parametrize("field", ["line", "column", "statements"])
def test_block_is_immutable(field: str) -> None:
    node = block()

    with pytest.raises(FrozenInstanceError):
        setattr(node, field, None)
