from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    Expression,
    ExpressionStatement,
    Identifier,
    Node,
    NumberLiteral,
    Statement,
)
from ars.tokens import Token, TokenType


def test_assignment_statement_retains_fields_position_and_hierarchy() -> None:
    value = NumberLiteral(line=4, column=14, value=10)
    statement = AssignmentStatement(
        line=4,
        column=7,
        name="value",
        value=value,
    )

    assert (statement.line, statement.column) == (4, 7)
    assert statement.name == "value"
    assert statement.value is value
    assert isinstance(statement, Statement)
    assert isinstance(statement, Node)


def test_assignment_statement_preserves_exact_name_spelling() -> None:
    value = NumberLiteral(line=1, column=8, value=1)
    statements = tuple(
        AssignmentStatement(
            line=1,
            column=1,
            name=name,
            value=value,
        )
        for name in ("value", "Value", "VALUE")
    )

    assert tuple(statement.name for statement in statements) == (
        "value",
        "Value",
        "VALUE",
    )
    assert len(set(statements)) == 3


def test_expression_statement_retains_fields_position_and_hierarchy() -> None:
    expression = BinaryExpression(
        line=2,
        column=5,
        left=NumberLiteral(line=2, column=5, value=1),
        operator=BinaryOperator.ADD,
        right=NumberLiteral(line=2, column=9, value=2),
    )
    statement = ExpressionStatement(
        line=expression.line,
        column=expression.column,
        expression=expression,
    )

    assert (statement.line, statement.column) == (2, 5)
    assert statement.expression is expression
    assert isinstance(statement, Statement)
    assert isinstance(statement, Node)


def test_statement_nodes_are_not_expressions() -> None:
    assignment = AssignmentStatement(
        line=1,
        column=1,
        name="value",
        value=NumberLiteral(line=1, column=8, value=1),
    )
    expression_statement = ExpressionStatement(
        line=1,
        column=1,
        expression=Identifier(line=1, column=1, name="value"),
    )

    assert not isinstance(assignment, Expression)
    assert not isinstance(expression_statement, Expression)
    assert not hasattr(assignment, "target")


def test_statement_nodes_are_passive_ars_ast_values() -> None:
    assignment = AssignmentStatement(
        line=1,
        column=1,
        name="value",
        value=NumberLiteral(line=1, column=8, value=1),
    )
    expression_statement = ExpressionStatement(
        line=1,
        column=1,
        expression=Identifier(line=1, column=1, name="value"),
    )

    assert not hasattr(assignment, "token")
    assert not hasattr(assignment, "execute")
    assert not hasattr(expression_statement, "token")
    assert not hasattr(expression_statement, "execute")
    assert not isinstance(assignment.value, (Token, TokenType))


def test_statement_nodes_have_structural_equality() -> None:
    assignment = AssignmentStatement(
        line=1,
        column=1,
        name="value",
        value=NumberLiteral(line=1, column=8, value=1),
    )
    expression_statement = ExpressionStatement(
        line=1,
        column=1,
        expression=Identifier(line=1, column=1, name="value"),
    )

    assert assignment == AssignmentStatement(
        line=1,
        column=1,
        name="value",
        value=NumberLiteral(line=1, column=8, value=1),
    )
    assert assignment != AssignmentStatement(
        line=1,
        column=1,
        name="other",
        value=NumberLiteral(line=1, column=8, value=1),
    )
    assert expression_statement == ExpressionStatement(
        line=1,
        column=1,
        expression=Identifier(line=1, column=1, name="value"),
    )


@pytest.mark.parametrize("field", ["line", "column", "name", "value"])
def test_assignment_statement_is_immutable(field: str) -> None:
    statement = AssignmentStatement(
        line=1,
        column=1,
        name="value",
        value=NumberLiteral(line=1, column=8, value=1),
    )

    with pytest.raises(FrozenInstanceError):
        setattr(statement, field, None)


@pytest.mark.parametrize("field", ["line", "column", "expression"])
def test_expression_statement_is_immutable(field: str) -> None:
    statement = ExpressionStatement(
        line=1,
        column=1,
        expression=Identifier(line=1, column=1, name="value"),
    )

    with pytest.raises(FrozenInstanceError):
        setattr(statement, field, None)
