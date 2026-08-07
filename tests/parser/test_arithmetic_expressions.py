import pytest

from ars.ast import (
    BinaryExpression,
    BinaryOperator,
    CallExpression,
    DurationLiteral,
    Expression,
    Identifier,
    MemberExpression,
    NumberLiteral,
    PercentageLiteral,
    RangeExpression,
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
        ("1 + 2", binary(number(1, 1), BinaryOperator.ADD, number(2, 5))),
        (
            "10 - 3",
            binary(number(10, 1), BinaryOperator.SUBTRACT, number(3, 6)),
        ),
        (
            "2 * 5",
            binary(number(2, 1), BinaryOperator.MULTIPLY, number(5, 5)),
        ),
        (
            "10 / 2",
            binary(number(10, 1), BinaryOperator.DIVIDE, number(2, 6)),
        ),
        (
            "80 % 3",
            binary(number(80, 1), BinaryOperator.MODULO, number(3, 6)),
        ),
    ],
)
def test_arithmetic_token_maps_to_binary_ast(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "1 + 2 * 3",
            binary(
                number(1, 1),
                BinaryOperator.ADD,
                binary(
                    number(2, 5),
                    BinaryOperator.MULTIPLY,
                    number(3, 9),
                ),
            ),
        ),
        (
            "1 * 2 + 3",
            binary(
                binary(
                    number(1, 1),
                    BinaryOperator.MULTIPLY,
                    number(2, 5),
                ),
                BinaryOperator.ADD,
                number(3, 9),
            ),
        ),
        (
            "(1 + 2) * 3",
            binary(
                binary(
                    number(1, 2),
                    BinaryOperator.ADD,
                    number(2, 6),
                ),
                BinaryOperator.MULTIPLY,
                number(3, 11),
            ),
        ),
    ],
)
def test_precedence_and_grouping_shape(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "10 - 3 - 2",
            binary(
                binary(
                    number(10, 1),
                    BinaryOperator.SUBTRACT,
                    number(3, 6),
                ),
                BinaryOperator.SUBTRACT,
                number(2, 10),
            ),
        ),
        (
            "20 / 5 / 2",
            binary(
                binary(
                    number(20, 1),
                    BinaryOperator.DIVIDE,
                    number(5, 6),
                ),
                BinaryOperator.DIVIDE,
                number(2, 10),
            ),
        ),
        (
            "8 / 2 * 4",
            binary(
                binary(
                    number(8, 1),
                    BinaryOperator.DIVIDE,
                    number(2, 5),
                ),
                BinaryOperator.MULTIPLY,
                number(4, 9),
            ),
        ),
        (
            "10 + 5 - 3",
            binary(
                binary(number(10, 1), BinaryOperator.ADD, number(5, 6)),
                BinaryOperator.SUBTRACT,
                number(3, 10),
            ),
        ),
    ],
)
def test_arithmetic_operators_are_left_associative(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "-2 * 3",
            binary(
                UnaryExpression(
                    line=1,
                    column=1,
                    operator=UnaryOperator.MINUS,
                    operand=number(2, 2),
                ),
                BinaryOperator.MULTIPLY,
                number(3, 6),
            ),
        ),
        (
            "1 + -2",
            binary(
                number(1, 1),
                BinaryOperator.ADD,
                UnaryExpression(
                    line=1,
                    column=5,
                    operator=UnaryOperator.MINUS,
                    operand=number(2, 6),
                ),
            ),
        ),
        (
            "- -2 * +3",
            binary(
                UnaryExpression(
                    line=1,
                    column=1,
                    operator=UnaryOperator.MINUS,
                    operand=UnaryExpression(
                        line=1,
                        column=3,
                        operator=UnaryOperator.MINUS,
                        operand=number(2, 4),
                    ),
                ),
                BinaryOperator.MULTIPLY,
                UnaryExpression(
                    line=1,
                    column=8,
                    operator=UnaryOperator.PLUS,
                    operand=number(3, 9),
                ),
            ),
        ),
    ],
)
def test_unary_binds_tighter_than_arithmetic(
    source: str, expected: BinaryExpression
) -> None:
    assert parse_complete(source) == expected


def test_not_prefix_regression_composes_with_arithmetic() -> None:
    assert parse_complete("not ready + 1") == binary(
        UnaryExpression(
            line=1,
            column=1,
            operator=UnaryOperator.NOT,
            operand=Identifier(line=1, column=5, name="ready"),
        ),
        BinaryOperator.ADD,
        number(1, 13),
    )


def test_complex_precedence_tree() -> None:
    assert parse_complete("1 + 2 * 3 - 4 / 2") == binary(
        binary(
            number(1, 1),
            BinaryOperator.ADD,
            binary(
                number(2, 5),
                BinaryOperator.MULTIPLY,
                number(3, 9),
            ),
        ),
        BinaryOperator.SUBTRACT,
        binary(
            number(4, 13),
            BinaryOperator.DIVIDE,
            number(2, 17),
        ),
    )


def test_grouped_complex_precedence_tree() -> None:
    assert parse_complete("(1 + 2) * (3 - 4)") == binary(
        binary(number(1, 2), BinaryOperator.ADD, number(2, 6)),
        BinaryOperator.MULTIPLY,
        binary(number(3, 12), BinaryOperator.SUBTRACT, number(4, 16)),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("80%", PercentageLiteral(line=1, column=1, value="80%")),
        (
            "80% + 5%",
            binary(
                PercentageLiteral(line=1, column=1, value="80%"),
                BinaryOperator.ADD,
                PercentageLiteral(line=1, column=7, value="5%"),
            ),
        ),
        (
            "3s + 2s",
            binary(
                DurationLiteral(line=1, column=1, value="3s"),
                BinaryOperator.ADD,
                DurationLiteral(line=1, column=6, value="2s"),
            ),
        ),
        (
            '"a" + "b"',
            binary(
                StringLiteral(line=1, column=1, value="a"),
                BinaryOperator.ADD,
                StringLiteral(line=1, column=7, value="b"),
            ),
        ),
    ],
)
def test_arithmetic_parser_does_not_evaluate_or_type_check(
    source: str, expected: Expression
) -> None:
    assert parse_complete(source) == expected


@pytest.mark.parametrize(
    ("source", "actual", "line", "column"),
    [
        ("1 +", TokenType.EOF, 1, 4),
        ("1 +\n2", TokenType.NEWLINE, 1, 4),
        ("(1 +)", TokenType.RPAREN, 1, 5),
        ("1 * / 2", TokenType.SLASH, 1, 5),
    ],
)
def test_invalid_arithmetic_rhs_reports_parser_error(
    source: str,
    actual: TokenType,
    line: int,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


@pytest.mark.parametrize(
    ("source", "right_type"),
    [
        ("foo + bar()", CallExpression),
        ("foo + response.data", MemberExpression),
    ],
)
def test_postfix_expression_composes_on_arithmetic_rhs(
    source: str, right_type: type[Expression]
) -> None:
    expression = parse_complete(source)

    assert isinstance(expression, BinaryExpression)
    assert expression.operator is BinaryOperator.ADD
    assert isinstance(expression.right, right_type)


def test_arithmetic_expression_composes_as_range_start() -> None:
    expression = parse_complete("1 + 2..10")

    assert isinstance(expression, RangeExpression)
    assert isinstance(expression.start, BinaryExpression)
    assert expression.start.operator is BinaryOperator.ADD
    assert expression.end == number(10, 8)


def test_adjacent_minus_characters_remain_a_comment_opener() -> None:
    tokens = Lexer("1--2").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 1, 1, 1),
        Token(TokenType.EOF, None, 1, 5),
    ]

    parser = Parser(tokens)
    assert parser.parse_expression() == number(1, 1)
    assert parser.is_at_end() is True


@pytest.mark.parametrize("source", ["1 - -2", "1 - (-2)"])
def test_subtraction_of_negative_expression_requires_lexical_separation(
    source: str,
) -> None:
    expression = parse_complete(source)

    assert isinstance(expression, BinaryExpression)
    assert expression.operator is BinaryOperator.SUBTRACT
    assert expression.left == number(1, 1)
    assert expression.right == UnaryExpression(
        line=1,
        column=5 if source == "1 - -2" else 6,
        operator=UnaryOperator.MINUS,
        operand=number(2, 6 if source == "1 - -2" else 7),
    )
