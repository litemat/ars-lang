import pytest

from ars.ast import (
    BinaryExpression,
    BinaryOperator,
    DurationLiteral,
    Expression,
    Identifier,
    NullLiteral,
    NumberLiteral,
    PercentageLiteral,
    StringLiteral,
    UnaryExpression,
    UnaryOperator,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


def parser_for(source: str) -> Parser:
    return Parser(Lexer(source).tokenize())


def parse_complete(source: str) -> Expression:
    parser = parser_for(source)
    expression = parser.parse_expression()
    assert parser.is_at_end() is True
    return expression


def identifier(name: str, column: int) -> Identifier:
    return Identifier(line=1, column=column, name=name)


def number(value: int | float, column: int) -> NumberLiteral:
    return NumberLiteral(line=1, column=column, value=value)


def binary(
    left: Expression,
    operator: BinaryOperator,
    right: Expression,
) -> BinaryExpression:
    return BinaryExpression(
        line=left.line,
        column=left.column,
        left=left,
        operator=operator,
        right=right,
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "a = b",
            binary(identifier("a", 1), BinaryOperator.EQUAL, identifier("b", 5)),
        ),
        (
            "a != b",
            binary(
                identifier("a", 1),
                BinaryOperator.NOT_EQUAL,
                identifier("b", 6),
            ),
        ),
        (
            "a < b",
            binary(identifier("a", 1), BinaryOperator.LESS, identifier("b", 5)),
        ),
        (
            "a <= b",
            binary(
                identifier("a", 1),
                BinaryOperator.LESS_EQUAL,
                identifier("b", 6),
            ),
        ),
        (
            "a > b",
            binary(
                identifier("a", 1),
                BinaryOperator.GREATER,
                identifier("b", 5),
            ),
        ),
        (
            "a >= b",
            binary(
                identifier("a", 1),
                BinaryOperator.GREATER_EQUAL,
                identifier("b", 6),
            ),
        ),
        (
            "value is null",
            binary(
                identifier("value", 1),
                BinaryOperator.IS,
                NullLiteral(line=1, column=10),
            ),
        ),
        (
            "port in ports",
            binary(
                identifier("port", 1),
                BinaryOperator.IN,
                identifier("ports", 9),
            ),
        ),
        (
            "ready and healthy",
            binary(
                identifier("ready", 1),
                BinaryOperator.AND,
                identifier("healthy", 11),
            ),
        ),
        (
            "ready or fallback",
            binary(
                identifier("ready", 1),
                BinaryOperator.OR,
                identifier("fallback", 10),
            ),
        ),
    ],
)
def test_comparison_and_logical_tokens_map_to_binary_ast(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


def test_equality_uses_one_eq_token_from_real_lexer() -> None:
    tokens = Lexer("a = b").tokenize()

    assert tokens == [
        Token(TokenType.IDENT, "a", 1, 1),
        Token(TokenType.EQ, "=", 1, 3),
        Token(TokenType.IDENT, "b", 1, 5),
        Token(TokenType.EOF, None, 1, 6),
    ]
    assert Parser(tokens).parse_expression().operator is BinaryOperator.EQUAL


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "a or b and c",
            binary(
                identifier("a", 1),
                BinaryOperator.OR,
                binary(
                    identifier("b", 6),
                    BinaryOperator.AND,
                    identifier("c", 12),
                ),
            ),
        ),
        (
            "a and b and c",
            binary(
                binary(
                    identifier("a", 1),
                    BinaryOperator.AND,
                    identifier("b", 7),
                ),
                BinaryOperator.AND,
                identifier("c", 13),
            ),
        ),
        (
            "a or b or c",
            binary(
                binary(
                    identifier("a", 1),
                    BinaryOperator.OR,
                    identifier("b", 6),
                ),
                BinaryOperator.OR,
                identifier("c", 11),
            ),
        ),
    ],
)
def test_logical_precedence_and_left_associativity(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


def test_comparisons_use_ordinary_left_associative_binary_shape() -> None:
    assert parse_complete("a < b < c") == binary(
        binary(
            identifier("a", 1),
            BinaryOperator.LESS,
            identifier("b", 5),
        ),
        BinaryOperator.LESS,
        identifier("c", 9),
    )


def test_arithmetic_binds_tighter_than_comparison() -> None:
    assert parse_complete("a + 1 >= b * 2") == binary(
        binary(identifier("a", 1), BinaryOperator.ADD, number(1, 5)),
        BinaryOperator.GREATER_EQUAL,
        binary(
            identifier("b", 10),
            BinaryOperator.MULTIPLY,
            number(2, 14),
        ),
    )


def test_addition_binds_before_equality() -> None:
    assert parse_complete("a + 1 = b") == binary(
        binary(identifier("a", 1), BinaryOperator.ADD, number(1, 5)),
        BinaryOperator.EQUAL,
        identifier("b", 9),
    )


def test_comparison_binds_tighter_than_and() -> None:
    assert parse_complete("usage >= 90% and ready") == binary(
        binary(
            identifier("usage", 1),
            BinaryOperator.GREATER_EQUAL,
            PercentageLiteral(line=1, column=10, value="90%"),
        ),
        BinaryOperator.AND,
        identifier("ready", 18),
    )


def test_comparisons_bind_tighter_than_or() -> None:
    assert parse_complete("a = b or c != d") == binary(
        binary(
            identifier("a", 1),
            BinaryOperator.EQUAL,
            identifier("b", 5),
        ),
        BinaryOperator.OR,
        binary(
            identifier("c", 10),
            BinaryOperator.NOT_EQUAL,
            identifier("d", 15),
        ),
    )


def test_mixed_comparison_and_logical_precedence() -> None:
    assert parse_complete("a = 1 and b != 2 or c >= 3") == binary(
        binary(
            binary(
                identifier("a", 1),
                BinaryOperator.EQUAL,
                number(1, 5),
            ),
            BinaryOperator.AND,
            binary(
                identifier("b", 11),
                BinaryOperator.NOT_EQUAL,
                number(2, 16),
            ),
        ),
        BinaryOperator.OR,
        binary(
            identifier("c", 21),
            BinaryOperator.GREATER_EQUAL,
            number(3, 26),
        ),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "(a or b) and c",
            binary(
                binary(
                    identifier("a", 2),
                    BinaryOperator.OR,
                    identifier("b", 7),
                ),
                BinaryOperator.AND,
                identifier("c", 14),
            ),
        ),
        (
            "(a + 1 = b * 2) and ready",
            binary(
                binary(
                    binary(
                        identifier("a", 2),
                        BinaryOperator.ADD,
                        number(1, 6),
                    ),
                    BinaryOperator.EQUAL,
                    binary(
                        identifier("b", 10),
                        BinaryOperator.MULTIPLY,
                        number(2, 14),
                    ),
                ),
                BinaryOperator.AND,
                identifier("ready", 21),
            ),
        ),
    ],
)
def test_grouping_overrides_logical_and_comparison_precedence(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


def test_grouped_comparison_returns_binary_expression_directly() -> None:
    assert parse_complete("(a = b)") == binary(
        identifier("a", 2),
        BinaryOperator.EQUAL,
        identifier("b", 6),
    )


def test_unary_not_regression_on_logical_rhs() -> None:
    assert parse_complete("ready and not failed") == binary(
        identifier("ready", 1),
        BinaryOperator.AND,
        UnaryExpression(
            line=1,
            column=11,
            operator=UnaryOperator.NOT,
            operand=identifier("failed", 15),
        ),
    )


def test_unary_minus_is_allowed_on_comparison_rhs() -> None:
    assert parse_complete("a = -1") == binary(
        identifier("a", 1),
        BinaryOperator.EQUAL,
        UnaryExpression(
            line=1,
            column=5,
            operator=UnaryOperator.MINUS,
            operand=number(1, 6),
        ),
    )


def test_grouping_makes_not_comparison_relationship_explicit() -> None:
    assert parse_complete("not (a = b)") == UnaryExpression(
        line=1,
        column=1,
        operator=UnaryOperator.NOT,
        operand=binary(
            identifier("a", 6),
            BinaryOperator.EQUAL,
            identifier("b", 10),
        ),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            '10 and "hello"',
            binary(
                number(10, 1),
                BinaryOperator.AND,
                StringLiteral(line=1, column=8, value="hello"),
            ),
        ),
        (
            "3s < 80%",
            binary(
                DurationLiteral(line=1, column=1, value="3s"),
                BinaryOperator.LESS,
                PercentageLiteral(line=1, column=6, value="80%"),
            ),
        ),
    ],
)
def test_parser_does_not_evaluate_or_type_check_binary_operands(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


def test_operator_text_inside_string_remains_one_literal() -> None:
    assert parse_complete('"a >= b and c"') == StringLiteral(
        line=1,
        column=1,
        value="a >= b and c",
    )


@pytest.mark.parametrize(
    ("source", "column"),
    [
        ("a =", 4),
        ("a !=", 5),
        ("a <", 4),
        ("a <=", 5),
        ("a >", 4),
        ("a >=", 5),
        ("a is", 5),
        ("a in", 5),
        ("a and", 6),
        ("a or", 5),
    ],
)
def test_missing_rhs_reports_parser_error_at_eof(
    source: str, column: int
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.EOF
    assert (error.value.line, error.value.column) == (1, column)
    assert parser.is_at_end() is True


@pytest.mark.parametrize(
    ("source", "column"),
    [("a and\nb", 6), ("a =\nb", 4)],
)
def test_newline_does_not_continue_binary_rhs(
    source: str, column: int
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.NEWLINE
    assert (error.value.line, error.value.column) == (1, column)
    assert parser.current().type is TokenType.NEWLINE


def test_invalid_prefix_on_comparison_rhs_reports_parser_error() -> None:
    parser = parser_for("a = * b")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.STAR
    assert (error.value.line, error.value.column) == (1, 5)
    assert parser.current().type is TokenType.STAR


@pytest.mark.parametrize(
    ("source", "remaining_type"),
    [
        ("a = 1..10", TokenType.RANGE),
        ("a = b ?? fallback", TokenType.NULL_COALESCE),
    ],
)
def test_future_infix_tokens_remain_current(
    source: str, remaining_type: TokenType
) -> None:
    parser = parser_for(source)

    expression = parser.parse_expression()

    assert isinstance(expression, BinaryExpression)
    assert expression.operator is BinaryOperator.EQUAL
    assert parser.current().type is remaining_type


@pytest.mark.parametrize(
    ("source", "remaining_type"),
    [
        ("check() = true", TokenType.LPAREN),
        ("response.code = 200", TokenType.DOT),
    ],
)
def test_postfix_expressions_remain_unsupported(
    source: str, remaining_type: TokenType
) -> None:
    parser = parser_for(source)

    assert isinstance(parser.parse_expression(), Identifier)
    assert parser.current().type is remaining_type


def test_colon_remains_outside_expression_assignment() -> None:
    parser = parser_for("value: 10")

    assert parser.parse_expression() == identifier("value", 1)
    assert parser.current().type is TokenType.COLON
