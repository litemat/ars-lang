import pytest

from ars.ast import (
    BooleanLiteral,
    DurationLiteral,
    Expression,
    Identifier,
    NullLiteral,
    NumberLiteral,
    PercentageLiteral,
    StringLiteral,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


def parser_for(source: str) -> Parser:
    return Parser(Lexer(source).tokenize())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("10", NumberLiteral(line=1, column=1, value=10)),
        ("server", Identifier(line=1, column=1, name="server")),
        ('"hello"', StringLiteral(line=1, column=1, value="hello")),
        ("true", BooleanLiteral(line=1, column=1, value=True)),
    ],
)
def test_ungrouped_primary_uses_expression_entry_point(
    source: str, expected: Expression
) -> None:
    parser = parser_for(source)

    assert parser.parse_expression() == expected
    assert parser.is_at_end() is True


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("(10)", NumberLiteral(line=1, column=2, value=10)),
        ("(3.14)", NumberLiteral(line=1, column=2, value=3.14)),
        ("(server)", Identifier(line=1, column=2, name="server")),
        ('("hello")', StringLiteral(line=1, column=2, value="hello")),
        ("('hello')", StringLiteral(line=1, column=2, value="hello")),
        ("(true)", BooleanLiteral(line=1, column=2, value=True)),
        ("(false)", BooleanLiteral(line=1, column=2, value=False)),
        ("(null)", NullLiteral(line=1, column=2)),
        ("(3s)", DurationLiteral(line=1, column=2, value="3s")),
        ("(92.5%)", PercentageLiteral(line=1, column=2, value="92.5%")),
    ],
)
def test_grouped_primary_returns_inner_ast_node_directly(
    source: str, expected: Expression
) -> None:
    parser = parser_for(source)

    expression = parser.parse_expression()

    assert expression == expected
    assert type(expression) is type(expected)
    assert parser.is_at_end() is True


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("(((10)))", NumberLiteral(line=1, column=4, value=10)),
        ("((server))", Identifier(line=1, column=3, name="server")),
        ("((true))", BooleanLiteral(line=1, column=3, value=True)),
        (
            '(("hello"))',
            StringLiteral(line=1, column=3, value="hello"),
        ),
    ],
)
def test_nested_grouping_recurses_and_preserves_inner_position(
    source: str, expected: Expression
) -> None:
    parser = parser_for(source)

    assert parser.parse_expression() == expected
    assert parser.is_at_end() is True


def test_minimum_binding_power_is_an_available_noop_foundation() -> None:
    parser = parser_for("10")

    assert parser.parse_expression(min_binding_power=100) == NumberLiteral(
        line=1,
        column=1,
        value=10,
    )


def test_grouping_consumes_closing_parenthesis_but_not_newline() -> None:
    parser = parser_for("(10)\n")

    assert parser.parse_expression() == NumberLiteral(
        line=1,
        column=2,
        value=10,
    )
    assert parser.current() == Token(TokenType.NEWLINE, "\n", 1, 5)


def test_expression_does_not_require_eof_after_primary() -> None:
    number = Token(TokenType.NUMBER, 10, 1, 1)
    closing = Token(TokenType.RPAREN, ")", 1, 3)
    eof = Token(TokenType.EOF, None, 1, 4)
    parser = Parser([number, closing, eof])

    assert parser.parse_expression() == NumberLiteral(
        line=1,
        column=1,
        value=10,
    )
    assert parser.current() is closing


def test_empty_grouping_fails_at_closing_parenthesis() -> None:
    parser = parser_for("()")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.RPAREN
    assert (error.value.line, error.value.column) == (1, 2)
    assert parser.current().type is TokenType.RPAREN


def test_missing_closing_parenthesis_fails_at_eof() -> None:
    parser = parser_for("(10")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected is TokenType.RPAREN
    assert error.value.actual is TokenType.EOF
    assert error.value.message == "Expected ')' after expression"
    assert (error.value.line, error.value.column) == (1, 4)
    assert parser.is_at_end() is True


def test_adjacent_expression_inside_group_fails_before_consuming_second() -> None:
    parser = parser_for("(10 20)")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected is TokenType.RPAREN
    assert error.value.actual is TokenType.NUMBER
    assert (error.value.line, error.value.column) == (1, 5)
    assert parser.current() == Token(TokenType.NUMBER, 20, 1, 5)


def test_unexpected_closing_parenthesis_is_not_an_expression() -> None:
    parser = parser_for(")")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.RPAREN
    assert parser.current().type is TokenType.RPAREN


@pytest.mark.parametrize(
    ("source", "expected", "remaining_type"),
    [
        (
            "1 + 2",
            NumberLiteral(line=1, column=1, value=1),
            TokenType.PLUS,
        ),
        (
            "1..10",
            NumberLiteral(line=1, column=1, value=1),
            TokenType.RANGE,
        ),
        (
            "value ?? fallback",
            Identifier(line=1, column=1, name="value"),
            TokenType.NULL_COALESCE,
        ),
        (
            'print("x")',
            Identifier(line=1, column=1, name="print"),
            TokenType.LPAREN,
        ),
        (
            "response.data",
            Identifier(line=1, column=1, name="response"),
            TokenType.DOT,
        ),
    ],
)
def test_future_infix_and_postfix_syntax_remains_unconsumed(
    source: str, expected: Expression, remaining_type: TokenType
) -> None:
    parser = parser_for(source)

    assert parser.parse_expression() == expected
    assert parser.current().type is remaining_type


@pytest.mark.parametrize(
    ("source", "actual"),
    [
        ("(1 + 2)", TokenType.PLUS),
        ("(1..10)", TokenType.RANGE),
        ("(value ?? fallback)", TokenType.NULL_COALESCE),
    ],
)
def test_future_infix_syntax_inside_group_is_rejected_at_operator(
    source: str, actual: TokenType
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected is TokenType.RPAREN
    assert error.value.actual is actual
    assert parser.current().type is actual


@pytest.mark.parametrize("source", ["-10", "(-10)", "not ready", "(not ready)"])
def test_unary_syntax_remains_unsupported(source: str) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual in (TokenType.MINUS, TokenType.NOT)
    assert parser.current().type is error.value.actual
