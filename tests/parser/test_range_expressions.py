import pytest

from ars.ast import (
    BinaryExpression,
    BinaryOperator,
    DurationLiteral,
    Expression,
    Identifier,
    NullCoalesceExpression,
    NumberLiteral,
    PercentageLiteral,
    RangeExpression,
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


def identifier(name: str, column: int) -> Identifier:
    return Identifier(line=1, column=column, name=name)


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


def range_expression(
    start: Expression,
    end: Expression,
    step: Expression | None = None,
) -> RangeExpression:
    return RangeExpression(
        line=start.line,
        column=start.column,
        start=start,
        end=end,
        step=step,
    )


def coalesce(
    left: Expression,
    right: Expression,
) -> NullCoalesceExpression:
    return NullCoalesceExpression(
        line=left.line,
        column=left.column,
        left=left,
        right=right,
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("1..10", range_expression(number(1, 1), number(10, 4))),
        ("1..1000", range_expression(number(1, 1), number(1000, 4))),
        (
            "start..end",
            range_expression(identifier("start", 1), identifier("end", 8)),
        ),
        (
            "2..1000 by 2",
            range_expression(number(2, 1), number(1000, 4), number(2, 12)),
        ),
        (
            "start..end by step",
            range_expression(
                identifier("start", 1),
                identifier("end", 8),
                identifier("step", 15),
            ),
        ),
    ],
)
def test_source_lexer_parser_range_ast_integration(
    source: str, expected: RangeExpression
) -> None:
    expression = parse_complete(source)

    assert expression == expected
    assert isinstance(expression, RangeExpression)


def test_omitted_by_preserves_step_as_none() -> None:
    expression = parse_complete("1..10")

    assert isinstance(expression, RangeExpression)
    assert expression.step is None


def test_range_position_uses_start_expression_position() -> None:
    parser = parser_for("   -10..10")

    assert parser.advance().type is TokenType.INDENT
    expression = parser.parse_expression()

    assert isinstance(expression, RangeExpression)
    assert (expression.line, expression.column) == (1, 4)
    assert isinstance(expression.start, UnaryExpression)
    assert (expression.start.line, expression.start.column) == (1, 4)
    assert parser.current().type is TokenType.DEDENT


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "-10..10",
            range_expression(
                UnaryExpression(
                    line=1,
                    column=1,
                    operator=UnaryOperator.MINUS,
                    operand=number(10, 2),
                ),
                number(10, 6),
            ),
        ),
        (
            "1..-10",
            range_expression(
                number(1, 1),
                UnaryExpression(
                    line=1,
                    column=4,
                    operator=UnaryOperator.MINUS,
                    operand=number(10, 5),
                ),
            ),
        ),
        (
            "10..1 by -1",
            range_expression(
                number(10, 1),
                number(1, 5),
                UnaryExpression(
                    line=1,
                    column=10,
                    operator=UnaryOperator.MINUS,
                    operand=number(1, 11),
                ),
            ),
        ),
    ],
)
def test_unary_expressions_compose_with_range_fields(
    source: str, expected: RangeExpression
) -> None:
    assert parse_complete(source) == expected


def test_arithmetic_binds_tighter_on_both_range_sides() -> None:
    assert parse_complete("1 + offset..limit * 2") == range_expression(
        binary(number(1, 1), BinaryOperator.ADD, identifier("offset", 5)),
        binary(
            identifier("limit", 13),
            BinaryOperator.MULTIPLY,
            number(2, 21),
        ),
    )


def test_arithmetic_step_is_part_of_range() -> None:
    assert parse_complete("1..10 by 1 + 1") == range_expression(
        number(1, 1),
        number(10, 4),
        binary(number(1, 10), BinaryOperator.ADD, number(1, 14)),
    )


def test_grouping_is_syntax_only_for_range() -> None:
    assert parse_complete("(1..10)") == range_expression(
        number(1, 2),
        number(10, 5),
    )


def test_grouped_arithmetic_endpoint_is_preserved() -> None:
    assert parse_complete("1..(10 + 2)") == range_expression(
        number(1, 1),
        binary(number(10, 5), BinaryOperator.ADD, number(2, 10)),
    )


def test_range_binds_tighter_than_membership() -> None:
    assert parse_complete("port in 1..65535") == binary(
        identifier("port", 1),
        BinaryOperator.IN,
        range_expression(number(1, 9), number(65535, 12)),
    )


def test_range_binds_tighter_than_membership_and_logical_and() -> None:
    assert parse_complete("port in 1..10 and ready") == binary(
        binary(
            identifier("port", 1),
            BinaryOperator.IN,
            range_expression(number(1, 9), number(10, 12)),
        ),
        BinaryOperator.AND,
        identifier("ready", 19),
    )


def test_comparison_after_range_remains_outside_range() -> None:
    assert parse_complete("1..10 < limit") == binary(
        range_expression(number(1, 1), number(10, 4)),
        BinaryOperator.LESS,
        identifier("limit", 9),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "1..10 ?? fallback",
            coalesce(
                range_expression(number(1, 1), number(10, 4)),
                identifier("fallback", 10),
            ),
        ),
        (
            "value ?? 1..10",
            coalesce(
                identifier("value", 1),
                range_expression(number(1, 10), number(10, 13)),
            ),
        ),
    ],
)
def test_range_binds_tighter_than_null_coalesce(
    source: str, expected: NullCoalesceExpression
) -> None:
    assert parse_complete(source) == expected


@pytest.mark.parametrize(
    ("source", "operator", "right"),
    [
        ("1..10 by 2 = expected", BinaryOperator.EQUAL, identifier("expected", 14)),
        ("1..10 by 2 and ready", BinaryOperator.AND, identifier("ready", 16)),
    ],
)
def test_weaker_operator_after_step_remains_outside_range(
    source: str,
    operator: BinaryOperator,
    right: Expression,
) -> None:
    expression = parse_complete(source)

    assert expression == binary(
        range_expression(number(1, 1), number(10, 4), number(2, 10)),
        operator,
        right,
    )


@pytest.mark.parametrize(
    ("source", "step"),
    [
        ("1..10 by 0", number(0, 10)),
        ("1..10 by 0.5", number(0.5, 10)),
        (
            "1s..10s",
            None,
        ),
        (
            "10%..90% by 5%",
            PercentageLiteral(line=1, column=13, value="5%"),
        ),
    ],
)
def test_parser_does_not_validate_range_types_or_step(
    source: str, step: Expression | None
) -> None:
    expression = parse_complete(source)

    assert isinstance(expression, RangeExpression)
    assert expression.step == step
    if source == "1s..10s":
        assert expression.start == DurationLiteral(line=1, column=1, value="1s")
        assert expression.end == DurationLiteral(line=1, column=5, value="10s")


@pytest.mark.parametrize(
    ("source", "actual", "line", "column"),
    [
        ("..10", TokenType.RANGE, 1, 1),
        ("1..", TokenType.EOF, 1, 4),
        ("1..\n10", TokenType.NEWLINE, 1, 4),
        ("1.. by 2", TokenType.BY, 1, 5),
        ("1..10 by", TokenType.EOF, 1, 9),
        ("1..10 by\n2", TokenType.NEWLINE, 1, 9),
        ("1..10 by * 2", TokenType.STAR, 1, 10),
    ],
)
def test_malformed_range_reports_parser_error_at_missing_expression(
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


def test_by_has_no_general_infix_role() -> None:
    parser = parser_for("1 by 2")

    assert parser.parse_expression() == number(1, 1)
    assert parser.current().type is TokenType.BY


def test_by_has_no_prefix_role_and_is_not_consumed_on_error() -> None:
    parser = parser_for("by 2")
    initial = parser.current()

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.BY
    assert parser.current() is initial


def test_ungrouped_chained_range_is_rejected_at_second_range() -> None:
    parser = parser_for("1..2..3")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "non-chained range"
    assert error.value.actual is TokenType.RANGE
    assert (error.value.line, error.value.column) == (1, 5)
    assert parser.current().type is TokenType.RANGE


def test_real_lexer_emits_range_and_by_tokens() -> None:
    assert Lexer("2..1000 by 2").tokenize() == [
        Token(TokenType.NUMBER, 2, 1, 1),
        Token(TokenType.RANGE, "..", 1, 2),
        Token(TokenType.NUMBER, 1000, 1, 4),
        Token(TokenType.BY, "by", 1, 9),
        Token(TokenType.NUMBER, 2, 1, 12),
        Token(TokenType.EOF, None, 1, 13),
    ]


def test_decimal_number_remains_one_float_token_and_primary_expression() -> None:
    tokens = Lexer("1.5").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 1.5, 1, 1),
        Token(TokenType.EOF, None, 1, 4),
    ]
    assert Parser(tokens).parse_expression() == number(1.5, 1)
