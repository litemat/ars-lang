from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    CallExpression,
    Expression,
    Identifier,
    MemberExpression,
    Node,
    NumberLiteral,
)
from ars.tokens import Token, TokenType


def test_member_expression_retains_fields_position_and_hierarchy() -> None:
    receiver = Identifier(line=3, column=7, name="response")
    expression = MemberExpression(
        line=receiver.line,
        column=receiver.column,
        object=receiver,
        member="data",
    )

    assert (expression.line, expression.column) == (3, 7)
    assert expression.object is receiver
    assert expression.member == "data"
    assert isinstance(expression, Expression)
    assert isinstance(expression, Node)


def test_member_expression_preserves_exact_member_spelling() -> None:
    receiver = Identifier(line=1, column=1, name="response")

    members = tuple(
        MemberExpression(
            line=receiver.line,
            column=receiver.column,
            object=receiver,
            member=name,
        )
        for name in ("data", "Data", "DATA")
    )

    assert tuple(expression.member for expression in members) == (
        "data",
        "Data",
        "DATA",
    )
    assert len(set(members)) == 3


def test_call_expression_retains_fields_position_and_hierarchy() -> None:
    callee = Identifier(line=5, column=9, name="connect")
    first = Identifier(line=5, column=17, name="host")
    second = NumberLiteral(line=5, column=23, value=443)
    expression = CallExpression(
        line=callee.line,
        column=callee.column,
        callee=callee,
        arguments=(first, second),
    )

    assert (expression.line, expression.column) == (5, 9)
    assert expression.callee is callee
    assert expression.arguments == (first, second)
    assert isinstance(expression.arguments, tuple)
    assert isinstance(expression, Expression)
    assert isinstance(expression, Node)


def test_zero_argument_call_uses_empty_tuple() -> None:
    expression = CallExpression(
        line=1,
        column=1,
        callee=Identifier(line=1, column=1, name="ping"),
    )

    assert expression.arguments == ()
    assert isinstance(expression.arguments, tuple)


def test_postfix_nodes_are_passive_ars_ast_values() -> None:
    receiver = Identifier(line=1, column=1, name="target")
    member = MemberExpression(
        line=1,
        column=1,
        object=receiver,
        member="ping",
    )
    call = CallExpression(
        line=1,
        column=1,
        callee=member,
        arguments=(),
    )

    assert not hasattr(member, "token")
    assert not hasattr(call, "token")
    assert not hasattr(call, "invoke")
    assert not hasattr(call, "evaluate")
    assert not isinstance(member.object, (Token, TokenType))
    assert not isinstance(call.callee, (Token, TokenType))


def test_postfix_expressions_have_structural_equality() -> None:
    expression = CallExpression(
        line=1,
        column=1,
        callee=MemberExpression(
            line=1,
            column=1,
            object=Identifier(line=1, column=1, name="target"),
            member="ping",
        ),
        arguments=(NumberLiteral(line=1, column=13, value=1),),
    )

    assert expression == CallExpression(
        line=1,
        column=1,
        callee=MemberExpression(
            line=1,
            column=1,
            object=Identifier(line=1, column=1, name="target"),
            member="ping",
        ),
        arguments=(NumberLiteral(line=1, column=13, value=1),),
    )
    assert expression != CallExpression(
        line=1,
        column=1,
        callee=MemberExpression(
            line=1,
            column=1,
            object=Identifier(line=1, column=1, name="target"),
            member="other",
        ),
        arguments=(NumberLiteral(line=1, column=13, value=1),),
    )


@pytest.mark.parametrize("field", ["line", "column", "object", "member"])
def test_member_expression_is_immutable(field: str) -> None:
    expression = MemberExpression(
        line=1,
        column=1,
        object=Identifier(line=1, column=1, name="response"),
        member="data",
    )

    with pytest.raises(FrozenInstanceError):
        setattr(expression, field, None)


@pytest.mark.parametrize("field", ["line", "column", "callee", "arguments"])
def test_call_expression_is_immutable(field: str) -> None:
    expression = CallExpression(
        line=1,
        column=1,
        callee=Identifier(line=1, column=1, name="ping"),
        arguments=(),
    )

    with pytest.raises(FrozenInstanceError):
        setattr(expression, field, None)
