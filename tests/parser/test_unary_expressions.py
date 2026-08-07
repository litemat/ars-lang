import pytest

from ars.ast import (
    BooleanLiteral,
    Identifier,
    NumberLiteral,
    StringLiteral,
    UnaryExpression,
    UnaryOperator,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


def parser_for(source: str) -> Parser:
    return Parser(Lexer(source).tokenize())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "-443",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=NumberLiteral(line=1, column=2, value=443),
            ),
        ),
        (
            "-10",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=NumberLiteral(line=1, column=2, value=10),
            ),
        ),
        (
            "+10",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.PLUS,
                operand=NumberLiteral(line=1, column=2, value=10),
            ),
        ),
        (
            "not ready",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.NOT,
                operand=Identifier(line=1, column=5, name="ready"),
            ),
        ),
        (
            "not true",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.NOT,
                operand=BooleanLiteral(line=1, column=5, value=True),
            ),
        ),
        (
            "+3.14",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.PLUS,
                operand=NumberLiteral(line=1, column=2, value=3.14),
            ),
        ),
    ],
)
def test_source_lexer_parser_unary_ast_integration(
    source: str, expected: UnaryExpression
) -> None:
    parser = parser_for(source)

    assert parser.parse_expression() == expected
    assert parser.is_at_end() is True


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "not not ready",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.NOT,
                operand=UnaryExpression(
                    line=1,
                    column=5,
                    operator=UnaryOperator.NOT,
                    operand=Identifier(line=1, column=9, name="ready"),
                ),
            ),
        ),
        (
            "- -10",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=UnaryExpression(
                    line=1,
                    column=3,
                    operator=UnaryOperator.MINUS,
                    operand=NumberLiteral(line=1, column=4, value=10),
                ),
            ),
        ),
        (
            "+ -10",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.PLUS,
                operand=UnaryExpression(
                    line=1,
                    column=3,
                    operator=UnaryOperator.MINUS,
                    operand=NumberLiteral(line=1, column=4, value=10),
                ),
            ),
        ),
    ],
)
def test_recursive_unary_parsing(
    source: str, expected: UnaryExpression
) -> None:
    parser = parser_for(source)

    assert parser.parse_expression() == expected
    assert parser.is_at_end() is True


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "(-10)",
            UnaryExpression(
                line=1,
                column=2,
                operator=UnaryOperator.MINUS,
                operand=NumberLiteral(line=1, column=3, value=10),
            ),
        ),
        (
            "-(10)",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=NumberLiteral(line=1, column=3, value=10),
            ),
        ),
        (
            "(((-10)))",
            UnaryExpression(
                line=1,
                column=4,
                operator=UnaryOperator.MINUS,
                operand=NumberLiteral(line=1, column=5, value=10),
            ),
        ),
        (
            "not (ready)",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.NOT,
                operand=Identifier(line=1, column=6, name="ready"),
            ),
        ),
    ],
)
def test_unary_and_grouping_compose_without_grouping_node(
    source: str, expected: UnaryExpression
) -> None:
    parser = parser_for(source)

    assert parser.parse_expression() == expected
    assert parser.is_at_end() is True


@pytest.mark.parametrize(
    ("source", "expected_operand"),
    [
        ('-"hello"', StringLiteral(line=1, column=2, value="hello")),
        ("not 10", NumberLiteral(line=1, column=5, value=10)),
    ],
)
def test_parser_does_not_type_check_unary_operand(
    source: str, expected_operand: StringLiteral | NumberLiteral
) -> None:
    parser = parser_for(source)

    expression = parser.parse_expression()

    assert isinstance(expression, UnaryExpression)
    assert expression.operand == expected_operand
    assert parser.is_at_end() is True


def test_unary_position_uses_operator_after_explicit_indent_token() -> None:
    parser = parser_for("   -10")

    assert parser.advance().type is TokenType.INDENT
    assert parser.parse_expression() == UnaryExpression(
        line=1,
        column=4,
        operator=UnaryOperator.MINUS,
        operand=NumberLiteral(line=1, column=5, value=10),
    )
    assert parser.current().type is TokenType.DEDENT


@pytest.mark.parametrize(
    ("source", "column"),
    [("-", 2), ("+", 2), ("not", 4)],
)
def test_missing_unary_operand_fails_at_eof(
    source: str, column: int
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.EOF
    assert (error.value.line, error.value.column) == (1, column)
    assert parser.is_at_end() is True


def test_newline_does_not_continue_unary_operand() -> None:
    parser = parser_for("-\n10")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.NEWLINE
    assert (error.value.line, error.value.column) == (1, 2)
    assert parser.current().type is TokenType.NEWLINE


def test_closing_parenthesis_cannot_be_unary_operand() -> None:
    parser = parser_for("(-)")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.RPAREN
    assert (error.value.line, error.value.column) == (1, 3)
    assert parser.current().type is TokenType.RPAREN


@pytest.mark.parametrize(
    ("source", "actual"),
    [("*10", TokenType.STAR), ("/10", TokenType.SLASH), ("%10", TokenType.MOD)],
)
def test_other_arithmetic_operators_are_not_prefix_operators(
    source: str, actual: TokenType
) -> None:
    parser = parser_for(source)
    initial = parser.current()

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is actual
    assert parser.current() is initial


@pytest.mark.parametrize(
    ("source", "expected", "remaining_type"),
    [
        (
            "1 + 2",
            NumberLiteral(line=1, column=1, value=1),
            TokenType.PLUS,
        ),
        (
            "-1 + 2",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=NumberLiteral(line=1, column=2, value=1),
            ),
            TokenType.PLUS,
        ),
        (
            "-1..10",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=NumberLiteral(line=1, column=2, value=1),
            ),
            TokenType.RANGE,
        ),
        (
            "-notify()",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=Identifier(line=1, column=2, name="notify"),
            ),
            TokenType.LPAREN,
        ),
        (
            "not response.ready",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.NOT,
                operand=Identifier(line=1, column=5, name="response"),
            ),
            TokenType.DOT,
        ),
    ],
)
def test_future_infix_and_postfix_syntax_remains_unconsumed(
    source: str,
    expected: NumberLiteral | UnaryExpression,
    remaining_type: TokenType,
) -> None:
    parser = parser_for(source)

    assert parser.parse_expression() == expected
    assert parser.current().type is remaining_type


def test_double_minus_without_separation_remains_a_comment() -> None:
    tokens = Lexer("--10").tokenize()

    assert tokens == [Token(TokenType.EOF, None, 1, 5)]

    parser = Parser(tokens)
    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.actual is TokenType.EOF
    assert parser.is_at_end() is True
