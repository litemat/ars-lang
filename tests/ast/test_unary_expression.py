from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    Expression,
    Identifier,
    Node,
    NumberLiteral,
    UnaryExpression,
    UnaryOperator,
)
from ars.tokens import TokenType


def test_unary_operator_has_only_ars_prefix_members() -> None:
    assert tuple(UnaryOperator) == (
        UnaryOperator.PLUS,
        UnaryOperator.MINUS,
        UnaryOperator.NOT,
    )
    assert tuple(operator.value for operator in UnaryOperator) == (
        "+",
        "-",
        "not",
    )


def test_unary_expression_retains_fields_and_hierarchy() -> None:
    operand = NumberLiteral(line=4, column=9, value=10)
    expression = UnaryExpression(
        line=4,
        column=8,
        operator=UnaryOperator.MINUS,
        operand=operand,
    )

    assert (expression.line, expression.column) == (4, 8)
    assert expression.operator is UnaryOperator.MINUS
    assert expression.operand is operand
    assert isinstance(expression, Expression)
    assert isinstance(expression, Node)


def test_operand_retains_its_own_source_position() -> None:
    operand = Identifier(line=7, column=17, name="ready")
    expression = UnaryExpression(
        line=7,
        column=13,
        operator=UnaryOperator.NOT,
        operand=operand,
    )

    assert (expression.line, expression.column) == (7, 13)
    assert (expression.operand.line, expression.operand.column) == (7, 17)


def test_unary_operator_is_not_a_lexer_token_type_or_runtime_callable() -> None:
    expression = UnaryExpression(
        line=1,
        column=1,
        operator=UnaryOperator.PLUS,
        operand=NumberLiteral(line=1, column=2, value=10),
    )

    assert not isinstance(expression.operator, TokenType)
    assert not callable(expression.operator)
    assert not hasattr(expression, "token")


def test_unary_expressions_have_structural_equality() -> None:
    expression = UnaryExpression(
        line=1,
        column=1,
        operator=UnaryOperator.MINUS,
        operand=NumberLiteral(line=1, column=2, value=10),
    )

    assert expression == UnaryExpression(
        line=1,
        column=1,
        operator=UnaryOperator.MINUS,
        operand=NumberLiteral(line=1, column=2, value=10),
    )
    assert expression != UnaryExpression(
        line=1,
        column=1,
        operator=UnaryOperator.PLUS,
        operand=NumberLiteral(line=1, column=2, value=10),
    )


@pytest.mark.parametrize("field", ["line", "column", "operator", "operand"])
def test_unary_expression_is_immutable(field: str) -> None:
    expression = UnaryExpression(
        line=1,
        column=1,
        operator=UnaryOperator.NOT,
        operand=Identifier(line=1, column=5, name="ready"),
    )

    with pytest.raises(FrozenInstanceError):
        setattr(expression, field, None)
