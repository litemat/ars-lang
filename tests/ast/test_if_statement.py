from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    AssignmentStatement,
    Block,
    ElifClause,
    Expression,
    Identifier,
    IfStatement,
    Node,
    NumberLiteral,
    Statement,
)
from ars.tokens import Token, TokenType


def assignment(value: int, line: int) -> AssignmentStatement:
    return AssignmentStatement(
        line=line,
        column=5,
        name="value",
        value=NumberLiteral(line=line, column=12, value=value),
    )


def block(value: int, line: int) -> Block:
    return Block(
        line=line,
        column=1,
        statements=(assignment(value, line),),
    )


def if_statement() -> IfStatement:
    return IfStatement(
        line=1,
        column=1,
        condition=Identifier(line=1, column=4, name="ready"),
        then_block=block(1, 2),
        elif_clauses=(
            ElifClause(
                line=3,
                column=1,
                condition=Identifier(line=3, column=6, name="fallback"),
                body=block(2, 4),
            ),
        ),
        else_block=block(0, 6),
    )


def test_if_statement_retains_fields_position_and_hierarchy() -> None:
    node = if_statement()

    assert (node.line, node.column) == (1, 1)
    assert node.condition == Identifier(line=1, column=4, name="ready")
    assert node.then_block == block(1, 2)
    assert node.elif_clauses[0].condition.name == "fallback"
    assert node.else_block == block(0, 6)
    assert isinstance(node, Statement)
    assert isinstance(node, Node)
    assert not isinstance(node, Expression)


def test_elif_clause_is_structural_node_not_statement() -> None:
    clause = if_statement().elif_clauses[0]

    assert (clause.line, clause.column) == (3, 1)
    assert clause.condition == Identifier(line=3, column=6, name="fallback")
    assert clause.body == block(2, 4)
    assert isinstance(clause, Node)
    assert not isinstance(clause, Statement)
    assert not isinstance(clause, Expression)


def test_if_defaults_represent_no_optional_branches() -> None:
    node = IfStatement(
        line=1,
        column=1,
        condition=Identifier(line=1, column=4, name="ready"),
        then_block=block(1, 2),
    )

    assert node.elif_clauses == ()
    assert isinstance(node.elif_clauses, tuple)
    assert node.else_block is None


def test_elif_clauses_are_an_ordered_immutable_tuple() -> None:
    node = if_statement()

    assert isinstance(node.elif_clauses, tuple)
    assert tuple(clause.condition.name for clause in node.elif_clauses) == (
        "fallback",
    )


def test_conditional_nodes_have_structural_equality() -> None:
    assert if_statement() == if_statement()
    assert if_statement() != IfStatement(
        line=1,
        column=1,
        condition=Identifier(line=1, column=4, name="other"),
        then_block=block(1, 2),
        elif_clauses=if_statement().elif_clauses,
        else_block=block(0, 6),
    )


def test_conditional_nodes_are_passive_ars_syntax_data() -> None:
    node = if_statement()
    clause = node.elif_clauses[0]

    for syntax_node in (node, clause):
        assert not hasattr(syntax_node, "token")
        assert not hasattr(syntax_node, "execute")
        assert not hasattr(syntax_node, "scope")
        assert not isinstance(syntax_node, (Token, TokenType))


@pytest.mark.parametrize(
    "field",
    ["line", "column", "condition", "then_block", "elif_clauses", "else_block"],
)
def test_if_statement_is_immutable(field: str) -> None:
    with pytest.raises(FrozenInstanceError):
        setattr(if_statement(), field, None)


@pytest.mark.parametrize("field", ["line", "column", "condition", "body"])
def test_elif_clause_is_immutable(field: str) -> None:
    clause = if_statement().elif_clauses[0]

    with pytest.raises(FrozenInstanceError):
        setattr(clause, field, None)
