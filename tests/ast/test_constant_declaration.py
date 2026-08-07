from dataclasses import FrozenInstanceError

import pytest

from ars.ast import (
    AssignmentStatement,
    ConstantDeclaration,
    Expression,
    Node,
    NumberLiteral,
    Statement,
)
from ars.tokens import Token, TokenType


def declaration(name: str = "limit") -> ConstantDeclaration:
    return ConstantDeclaration(
        line=3,
        column=5,
        name=name,
        value=NumberLiteral(line=3, column=13, value=10),
    )


def test_constant_declaration_retains_fields_position_and_hierarchy() -> None:
    value = NumberLiteral(line=3, column=13, value=10)
    node = ConstantDeclaration(
        line=3,
        column=5,
        name="limit",
        value=value,
    )

    assert (node.line, node.column) == (3, 5)
    assert node.name == "limit"
    assert node.value is value
    assert isinstance(node, Statement)
    assert isinstance(node, Node)
    assert not isinstance(node, Expression)


def test_constant_declaration_preserves_exact_name_without_hash() -> None:
    nodes = tuple(declaration(name) for name in ("limit", "Limit", "LIMIT"))

    assert tuple(node.name for node in nodes) == ("limit", "Limit", "LIMIT")
    assert all(not node.name.startswith("#") for node in nodes)


def test_constant_declaration_is_distinct_from_assignment_statement() -> None:
    constant = declaration()
    assignment = AssignmentStatement(
        line=constant.line,
        column=constant.column,
        name=constant.name,
        value=constant.value,
    )

    assert not isinstance(constant, AssignmentStatement)
    assert constant != assignment
    assert not hasattr(constant, "is_constant")


def test_constant_declaration_has_structural_equality() -> None:
    assert declaration() == declaration()
    assert declaration("limit") != declaration("other")


def test_constant_declaration_is_passive_ars_syntax_data() -> None:
    node = declaration()

    assert not hasattr(node, "token")
    assert not hasattr(node, "execute")
    assert not hasattr(node, "scope")
    assert not isinstance(node.value, (Token, TokenType))


@pytest.mark.parametrize("field", ["line", "column", "name", "value"])
def test_constant_declaration_is_immutable(field: str) -> None:
    node = declaration()

    with pytest.raises(FrozenInstanceError):
        setattr(node, field, None)
