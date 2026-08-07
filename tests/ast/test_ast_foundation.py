from dataclasses import FrozenInstanceError, dataclass

import pytest

from ars.ast import (
    BooleanLiteral,
    DurationLiteral,
    Expression,
    Identifier,
    Literal,
    Node,
    NullLiteral,
    NumberLiteral,
    PercentageLiteral,
    Program,
    Statement,
    StringLiteral,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class NamedStatement(Statement):
    name: str


def test_base_hierarchy_and_positions() -> None:
    node = Node(line=3, column=7)

    assert (node.line, node.column) == (3, 7)
    assert issubclass(Statement, Node)
    assert issubclass(Expression, Node)
    assert issubclass(Program, Node)


def test_identifier_preserves_name_position_and_hierarchy() -> None:
    identifier = Identifier(line=2, column=5, name="server")

    assert identifier.name == "server"
    assert (identifier.line, identifier.column) == (2, 5)
    assert isinstance(identifier, Expression)
    assert isinstance(identifier, Node)


def test_identifier_spelling_is_case_sensitive_and_unchanged() -> None:
    identifiers = tuple(
        Identifier(line=1, column=1, name=name)
        for name in ("server", "Server", "SERVER")
    )

    assert tuple(identifier.name for identifier in identifiers) == (
        "server",
        "Server",
        "SERVER",
    )
    assert len(set(identifiers)) == 3


@pytest.mark.parametrize(("value", "value_type"), [(10, int), (3.14, float)])
def test_number_literal_preserves_numeric_value_type(
    value: int | float, value_type: type[int] | type[float]
) -> None:
    literal = NumberLiteral(line=4, column=9, value=value)

    assert literal.value == value
    assert type(literal.value) is value_type
    assert (literal.line, literal.column) == (4, 9)


def test_string_literal_preserves_already_decoded_value() -> None:
    literal = StringLiteral(line=1, column=8, value="hello\nworld")

    assert literal.value == "hello\nworld"
    assert literal.value.splitlines() == ["hello", "world"]


@pytest.mark.parametrize("value", [True, False])
def test_boolean_literal_preserves_boolean_value(value: bool) -> None:
    literal = BooleanLiteral(line=1, column=1, value=value)

    assert literal.value is value
    assert type(literal.value) is bool


def test_null_literal_has_none_value() -> None:
    assert NullLiteral(line=1, column=1).value is None
    assert NullLiteral(line=2, column=3, value=None).value is None


@pytest.mark.parametrize("value", ["500ms", "3s", "5m", "24h", "0.5s"])
def test_duration_literal_preserves_lexical_value(value: str) -> None:
    literal = DurationLiteral(line=1, column=1, value=value)

    assert literal.value == value
    assert type(literal.value) is str


@pytest.mark.parametrize("value", ["80%", "92.5%"])
def test_percentage_literal_preserves_lexical_value(value: str) -> None:
    literal = PercentageLiteral(line=1, column=1, value=value)

    assert literal.value == value
    assert type(literal.value) is str


@pytest.mark.parametrize(
    "literal",
    [
        NumberLiteral(line=1, column=1, value=10),
        StringLiteral(line=1, column=1, value="value"),
        BooleanLiteral(line=1, column=1, value=True),
        NullLiteral(line=1, column=1),
        DurationLiteral(line=1, column=1, value="3s"),
        PercentageLiteral(line=1, column=1, value="92.5%"),
    ],
)
def test_literal_hierarchy(literal: Literal) -> None:
    assert isinstance(literal, Literal)
    assert isinstance(literal, Expression)
    assert isinstance(literal, Node)


def test_empty_program_uses_an_immutable_statement_tuple() -> None:
    program = Program(line=1, column=1, statements=())

    assert program.statements == ()
    assert isinstance(program.statements, tuple)


def test_program_preserves_statement_order() -> None:
    first = NamedStatement(line=1, column=1, name="first")
    second = NamedStatement(line=2, column=1, name="second")
    third = NamedStatement(line=3, column=1, name="third")
    program = Program(
        line=1,
        column=1,
        statements=(first, second, third),
    )

    assert program.statements == (first, second, third)


def test_nodes_have_structural_equality() -> None:
    identifier = Identifier(line=1, column=1, name="value")

    assert identifier == Identifier(line=1, column=1, name="value")
    assert identifier != Identifier(line=1, column=2, name="value")
    assert identifier != Identifier(line=1, column=1, name="other")


@pytest.mark.parametrize(
    ("node", "field", "replacement"),
    [
        (Identifier(line=1, column=1, name="value"), "name", "other"),
        (NumberLiteral(line=1, column=1, value=1), "value", 2),
        (Node(line=1, column=1), "line", 2),
        (Node(line=1, column=1), "column", 2),
        (Program(line=1, column=1, statements=()), "statements", ()),
    ],
)
def test_ast_nodes_are_immutable(
    node: Node, field: str, replacement: object
) -> None:
    with pytest.raises(FrozenInstanceError):
        setattr(node, field, replacement)


def test_default_repr_contains_node_data() -> None:
    representation = repr(Identifier(line=4, column=8, name="server"))

    assert "Identifier" in representation
    assert "line=4" in representation
    assert "column=8" in representation
    assert "name='server'" in representation
