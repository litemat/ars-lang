import pytest

from ars.ast import (
    BinaryExpression,
    BinaryOperator,
    BooleanLiteral,
    CallExpression,
    DurationLiteral,
    Expression,
    Identifier,
    MemberExpression,
    NullCoalesceExpression,
    NullLiteral,
    NumberLiteral,
    RangeExpression,
    UnaryExpression,
    UnaryOperator,
)
from ars.lexer import Lexer, LexerError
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
        (
            "value ?? fallback",
            coalesce(identifier("value", 1), identifier("fallback", 10)),
        ),
        (
            "null ?? 10",
            coalesce(NullLiteral(line=1, column=1), number(10, 9)),
        ),
        (
            "false ?? true",
            coalesce(
                BooleanLiteral(line=1, column=1, value=False),
                BooleanLiteral(line=1, column=10, value=True),
            ),
        ),
        (
            "timeout ?? 3s",
            coalesce(
                identifier("timeout", 1),
                DurationLiteral(line=1, column=12, value="3s"),
            ),
        ),
    ],
)
def test_source_lexer_parser_null_coalesce_ast_integration(
    source: str, expected: NullCoalesceExpression
) -> None:
    expression = parse_complete(source)

    assert expression == expected
    assert isinstance(expression, NullCoalesceExpression)


def test_false_coalescing_is_not_boolean_or() -> None:
    expression = parse_complete("false ?? true")

    assert isinstance(expression, NullCoalesceExpression)
    assert not isinstance(expression, BinaryExpression)


def test_null_coalesce_is_right_associative() -> None:
    expression = parse_complete("a ?? b ?? c")

    assert expression == coalesce(
        identifier("a", 1),
        coalesce(identifier("b", 6), identifier("c", 11)),
    )
    assert isinstance(expression, NullCoalesceExpression)
    assert isinstance(expression.right, NullCoalesceExpression)
    assert not isinstance(expression.left, NullCoalesceExpression)


def test_explicit_left_grouping_overrides_right_associativity() -> None:
    assert parse_complete("(a ?? b) ?? c") == coalesce(
        coalesce(identifier("a", 2), identifier("b", 7)),
        identifier("c", 13),
    )


def test_explicit_right_grouping_preserves_right_nesting() -> None:
    assert parse_complete("a ?? (b ?? c)") == coalesce(
        identifier("a", 1),
        coalesce(identifier("b", 7), identifier("c", 12)),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "a or b ?? c",
            coalesce(
                binary(
                    identifier("a", 1),
                    BinaryOperator.OR,
                    identifier("b", 6),
                ),
                identifier("c", 11),
            ),
        ),
        (
            "a ?? b or c",
            coalesce(
                identifier("a", 1),
                binary(
                    identifier("b", 6),
                    BinaryOperator.OR,
                    identifier("c", 11),
                ),
            ),
        ),
        (
            "a and b or c ?? fallback",
            coalesce(
                binary(
                    binary(
                        identifier("a", 1),
                        BinaryOperator.AND,
                        identifier("b", 7),
                    ),
                    BinaryOperator.OR,
                    identifier("c", 12),
                ),
                identifier("fallback", 17),
            ),
        ),
    ],
)
def test_logical_operators_bind_tighter_than_null_coalesce(
    source: str, expected: NullCoalesceExpression
) -> None:
    assert parse_complete(source) == expected


def test_arithmetic_binds_tighter_on_both_sides() -> None:
    assert parse_complete("a + 1 ?? b * 2") == coalesce(
        binary(identifier("a", 1), BinaryOperator.ADD, number(1, 5)),
        binary(
            identifier("b", 10),
            BinaryOperator.MULTIPLY,
            number(2, 14),
        ),
    )


def test_comparisons_bind_tighter_on_both_sides() -> None:
    assert parse_complete("a = b ?? c != d") == coalesce(
        binary(
            identifier("a", 1),
            BinaryOperator.EQUAL,
            identifier("b", 5),
        ),
        binary(
            identifier("c", 10),
            BinaryOperator.NOT_EQUAL,
            identifier("d", 15),
        ),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "-1 ?? 2",
            coalesce(
                UnaryExpression(
                    line=1,
                    column=1,
                    operator=UnaryOperator.MINUS,
                    operand=number(1, 2),
                ),
                number(2, 7),
            ),
        ),
        (
            "value ?? -1",
            coalesce(
                identifier("value", 1),
                UnaryExpression(
                    line=1,
                    column=10,
                    operator=UnaryOperator.MINUS,
                    operand=number(1, 11),
                ),
            ),
        ),
        (
            "not ready ?? fallback",
            coalesce(
                UnaryExpression(
                    line=1,
                    column=1,
                    operator=UnaryOperator.NOT,
                    operand=identifier("ready", 5),
                ),
                identifier("fallback", 14),
            ),
        ),
    ],
)
def test_unary_expressions_bind_tighter_than_null_coalesce(
    source: str, expected: NullCoalesceExpression
) -> None:
    assert parse_complete(source) == expected


def test_position_uses_left_expression_after_explicit_indent_token() -> None:
    parser = parser_for("   value ?? fallback")

    assert parser.advance().type is TokenType.INDENT
    assert parser.parse_expression() == coalesce(
        identifier("value", 4),
        identifier("fallback", 13),
    )
    assert parser.current().type is TokenType.DEDENT


@pytest.mark.parametrize(
    ("source", "actual", "column"),
    [
        ("value ??", TokenType.EOF, 9),
        ("value ??\nfallback", TokenType.NEWLINE, 9),
        ("(value ??)", TokenType.RPAREN, 10),
        ("value ?? * fallback", TokenType.STAR, 10),
        ("a ?? ?? b", TokenType.NULL_COALESCE, 6),
    ],
)
def test_invalid_null_coalesce_rhs_reports_parser_error(
    source: str, actual: TokenType, column: int
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (1, column)
    assert parser.current().type is actual


def test_null_coalesce_has_no_prefix_role_and_is_not_consumed_on_error() -> None:
    parser = parser_for("?? fallback")
    operator = parser.current()

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.NULL_COALESCE
    assert (error.value.line, error.value.column) == (1, 1)
    assert parser.current() is operator


def test_range_on_fallback_side_binds_inside_null_coalesce() -> None:
    assert parse_complete("a ?? 1..10") == coalesce(
        identifier("a", 1),
        RangeExpression(
            line=1,
            column=6,
            start=number(1, 6),
            end=number(10, 9),
            step=None,
        ),
    )


def test_range_before_coalesce_becomes_left_operand() -> None:
    assert parse_complete("1..10 ?? fallback") == coalesce(
        RangeExpression(
            line=1,
            column=1,
            start=number(1, 1),
            end=number(10, 4),
            step=None,
        ),
        identifier("fallback", 10),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "loaded ?? fallback()",
            coalesce(
                identifier("loaded", 1),
                CallExpression(
                    line=1,
                    column=11,
                    callee=identifier("fallback", 11),
                    arguments=(),
                ),
            ),
        ),
        (
            "config.timeout ?? 3s",
            coalesce(
                MemberExpression(
                    line=1,
                    column=1,
                    object=identifier("config", 1),
                    member="timeout",
                ),
                DurationLiteral(line=1, column=19, value="3s"),
            ),
        ),
    ],
)
def test_postfix_expressions_compose_with_null_coalesce(
    source: str, expected: NullCoalesceExpression
) -> None:
    assert parse_complete(source) == expected


def test_real_lexer_emits_one_null_coalesce_token() -> None:
    assert Lexer("value ?? fallback").tokenize() == [
        Token(TokenType.IDENT, "value", 1, 1),
        Token(TokenType.NULL_COALESCE, "??", 1, 7),
        Token(TokenType.IDENT, "fallback", 1, 10),
        Token(TokenType.EOF, None, 1, 18),
    ]


def test_bare_question_mark_remains_lexically_unsupported() -> None:
    with pytest.raises(LexerError) as error:
        Lexer("?").tokenize()

    assert error.value.character == "?"
    assert (error.value.line, error.value.column) == (1, 1)
