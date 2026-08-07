from dataclasses import FrozenInstanceError

import pytest

from ars.ast import Expression, Identifier, Node, NullCoalesceExpression
from ars.tokens import TokenType


def test_null_coalesce_expression_retains_fields_and_hierarchy() -> None:
    left = Identifier(line=3, column=7, name="value")
    right = Identifier(line=3, column=16, name="fallback")
    expression = NullCoalesceExpression(
        line=3,
        column=7,
        left=left,
        right=right,
    )

    assert (expression.line, expression.column) == (3, 7)
    assert expression.left is left
    assert expression.right is right
    assert isinstance(expression, Expression)
    assert isinstance(expression, Node)


def test_null_coalesce_expression_has_no_operator_representation() -> None:
    expression = NullCoalesceExpression(
        line=1,
        column=1,
        left=Identifier(line=1, column=1, name="value"),
        right=Identifier(line=1, column=10, name="fallback"),
    )

    assert not hasattr(expression, "operator")
    assert not hasattr(expression, "token")
    assert all(
        not isinstance(value, TokenType)
        for value in (expression.left, expression.right)
    )


def test_null_coalesce_expressions_have_structural_equality() -> None:
    expression = NullCoalesceExpression(
        line=1,
        column=1,
        left=Identifier(line=1, column=1, name="value"),
        right=Identifier(line=1, column=10, name="fallback"),
    )

    assert expression == NullCoalesceExpression(
        line=1,
        column=1,
        left=Identifier(line=1, column=1, name="value"),
        right=Identifier(line=1, column=10, name="fallback"),
    )
    assert expression != NullCoalesceExpression(
        line=1,
        column=1,
        left=Identifier(line=1, column=1, name="value"),
        right=Identifier(line=1, column=10, name="other"),
    )


@pytest.mark.parametrize("field", ["line", "column", "left", "right"])
def test_null_coalesce_expression_is_immutable(field: str) -> None:
    expression = NullCoalesceExpression(
        line=1,
        column=1,
        left=Identifier(line=1, column=1, name="value"),
        right=Identifier(line=1, column=10, name="fallback"),
    )

    with pytest.raises(FrozenInstanceError):
        setattr(expression, field, None)
