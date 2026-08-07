from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    Node,
    NumberLiteral,
    UnaryOperator,
)
from ars.tokens import TokenType


def test_binary_operator_has_exact_supported_infix_members() -> None:
    assert tuple(BinaryOperator) == (
        BinaryOperator.ADD,
        BinaryOperator.SUBTRACT,
        BinaryOperator.MULTIPLY,
        BinaryOperator.DIVIDE,
        BinaryOperator.MODULO,
        BinaryOperator.EQUAL,
        BinaryOperator.NOT_EQUAL,
        BinaryOperator.LESS,
        BinaryOperator.LESS_EQUAL,
        BinaryOperator.GREATER,
        BinaryOperator.GREATER_EQUAL,
        BinaryOperator.IS,
        BinaryOperator.IN,
        BinaryOperator.AND,
        BinaryOperator.OR,
    )
    assert tuple(operator.value for operator in BinaryOperator) == (
        "+",
        "-",
        "*",
        "/",
        "%",
        "=",
        "!=",
        "<",
        "<=",
        ">",
        ">=",
        "is",
        "in",
        "and",
        "or",
    )


def test_binary_and_unary_operator_roles_are_distinct() -> None:
    assert BinaryOperator.ADD is not UnaryOperator.PLUS
    assert BinaryOperator.SUBTRACT is not UnaryOperator.MINUS
    assert type(BinaryOperator.ADD) is BinaryOperator
    assert type(UnaryOperator.PLUS) is UnaryOperator


def test_binary_expression_retains_fields_and_hierarchy() -> None:
    left = NumberLiteral(line=4, column=8, value=1)
    right = NumberLiteral(line=4, column=12, value=2)
    expression = BinaryExpression(
        line=4,
        column=8,
        left=left,
        operator=BinaryOperator.ADD,
        right=right,
    )

    assert (expression.line, expression.column) == (4, 8)
    assert expression.left is left
    assert expression.operator is BinaryOperator.ADD
    assert expression.right is right
    assert isinstance(expression, Expression)
    assert isinstance(expression, Node)


def test_binary_operator_is_not_a_lexer_token_type_or_runtime_callable() -> None:
    expression = BinaryExpression(
        line=1,
        column=1,
        left=NumberLiteral(line=1, column=1, value=8),
        operator=BinaryOperator.DIVIDE,
        right=NumberLiteral(line=1, column=5, value=2),
    )

    assert not isinstance(expression.operator, TokenType)
    assert not callable(expression.operator)
    assert not hasattr(expression, "token")


def test_binary_expressions_have_structural_equality() -> None:
    expression = BinaryExpression(
        line=1,
        column=1,
        left=NumberLiteral(line=1, column=1, value=10),
        operator=BinaryOperator.SUBTRACT,
        right=NumberLiteral(line=1, column=6, value=3),
    )

    assert expression == BinaryExpression(
        line=1,
        column=1,
        left=NumberLiteral(line=1, column=1, value=10),
        operator=BinaryOperator.SUBTRACT,
        right=NumberLiteral(line=1, column=6, value=3),
    )
    assert expression != BinaryExpression(
        line=1,
        column=1,
        left=NumberLiteral(line=1, column=1, value=10),
        operator=BinaryOperator.ADD,
        right=NumberLiteral(line=1, column=6, value=3),
    )


@pytest.mark.parametrize(
    "field", ["line", "column", "left", "operator", "right"]
)
def test_binary_expression_is_immutable(field: str) -> None:
    expression = BinaryExpression(
        line=1,
        column=1,
        left=NumberLiteral(line=1, column=1, value=10),
        operator=BinaryOperator.MODULO,
        right=NumberLiteral(line=1, column=6, value=3),
    )

    with pytest.raises(FrozenInstanceError):
        setattr(expression, field, None)
