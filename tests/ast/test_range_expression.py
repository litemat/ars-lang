from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    BinaryOperator,
    Expression,
    Identifier,
    Node,
    NumberLiteral,
    RangeExpression,
)
from ars.tokens import TokenType


def test_range_expression_without_step_retains_fields_and_hierarchy() -> None:
    start = NumberLiteral(line=2, column=3, value=1)
    end = NumberLiteral(line=2, column=6, value=10)
    expression = RangeExpression(
        line=2,
        column=3,
        start=start,
        end=end,
    )

    assert (expression.line, expression.column) == (2, 3)
    assert expression.start is start
    assert expression.end is end
    assert expression.step is None
    assert isinstance(expression, Expression)
    assert isinstance(expression, Node)


def test_range_expression_preserves_expression_step() -> None:
    step = Identifier(line=4, column=18, name="step")
    expression = RangeExpression(
        line=4,
        column=2,
        start=Identifier(line=4, column=2, name="start"),
        end=Identifier(line=4, column=9, name="end"),
        step=step,
    )

    assert expression.step is step
    assert isinstance(expression.step, Expression)


def test_range_expression_has_no_token_or_runtime_representation() -> None:
    expression = RangeExpression(
        line=1,
        column=1,
        start=NumberLiteral(line=1, column=1, value=1),
        end=NumberLiteral(line=1, column=4, value=10),
    )

    assert not hasattr(expression, "operator")
    assert not hasattr(expression, "token")
    assert not hasattr(expression, "inclusive")
    assert not hasattr(expression, "range")
    assert all(
        not isinstance(value, TokenType)
        for value in (expression.start, expression.end, expression.step)
    )


def test_range_and_by_are_not_binary_operators() -> None:
    assert not hasattr(BinaryOperator, "RANGE")
    assert not hasattr(BinaryOperator, "BY")


def test_range_expressions_have_structural_equality() -> None:
    expression = RangeExpression(
        line=1,
        column=1,
        start=NumberLiteral(line=1, column=1, value=1),
        end=NumberLiteral(line=1, column=4, value=10),
        step=NumberLiteral(line=1, column=10, value=2),
    )

    assert expression == RangeExpression(
        line=1,
        column=1,
        start=NumberLiteral(line=1, column=1, value=1),
        end=NumberLiteral(line=1, column=4, value=10),
        step=NumberLiteral(line=1, column=10, value=2),
    )
    assert expression != RangeExpression(
        line=1,
        column=1,
        start=NumberLiteral(line=1, column=1, value=1),
        end=NumberLiteral(line=1, column=4, value=10),
        step=None,
    )


@pytest.mark.parametrize(
    "field", ["line", "column", "start", "end", "step"]
)
def test_range_expression_is_immutable(field: str) -> None:
    expression = RangeExpression(
        line=1,
        column=1,
        start=NumberLiteral(line=1, column=1, value=1),
        end=NumberLiteral(line=1, column=4, value=10),
    )

    with pytest.raises(FrozenInstanceError):
        setattr(expression, field, None)
