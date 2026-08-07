import pytest

import ars.ast as ars_ast
from ars.ast import (
    BinaryExpression,
    BinaryOperator,
    CallExpression,
    DurationLiteral,
    Expression,
    Identifier,
    MemberExpression,
    NullCoalesceExpression,
    NumberLiteral,
    RangeExpression,
    StringLiteral,
    UnaryExpression,
    UnaryOperator,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import TokenType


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


def member(receiver: Expression, name: str) -> MemberExpression:
    return MemberExpression(
        line=receiver.line,
        column=receiver.column,
        object=receiver,
        member=name,
    )


def call(callee: Expression, *arguments: Expression) -> CallExpression:
    return CallExpression(
        line=callee.line,
        column=callee.column,
        callee=callee,
        arguments=arguments,
    )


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
) -> RangeExpression:
    return RangeExpression(
        line=start.line,
        column=start.column,
        start=start,
        end=end,
        step=None,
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
            "response.data",
            member(identifier("response", 1), "data"),
        ),
        (
            "response.Data",
            member(identifier("response", 1), "Data"),
        ),
        (
            "response.data.value",
            member(member(identifier("response", 1), "data"), "value"),
        ),
    ],
)
def test_source_lexer_parser_member_ast_integration(
    source: str, expected: MemberExpression
) -> None:
    expression = parse_complete(source)

    assert expression == expected
    assert isinstance(expression, MemberExpression)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("ping()", call(identifier("ping", 1))),
        (
            'print("hello")',
            call(
                identifier("print", 1),
                StringLiteral(line=1, column=7, value="hello"),
            ),
        ),
        (
            "connect(host, 443, 3s)",
            call(
                identifier("connect", 1),
                identifier("host", 9),
                number(443, 15),
                DurationLiteral(line=1, column=20, value="3s"),
            ),
        ),
    ],
)
def test_source_lexer_parser_call_ast_integration(
    source: str, expected: CallExpression
) -> None:
    expression = parse_complete(source)

    assert expression == expected
    assert isinstance(expression, CallExpression)
    assert isinstance(expression.arguments, tuple)


def test_call_arguments_are_complete_ordered_expressions() -> None:
    assert parse_complete(
        "f(1 + 2, value ?? fallback, 1..10)"
    ) == call(
        identifier("f", 1),
        binary(number(1, 3), BinaryOperator.ADD, number(2, 7)),
        coalesce(identifier("value", 10), identifier("fallback", 19)),
        range_expression(number(1, 29), number(10, 32)),
    )


def test_equality_inside_call_is_positional_expression_not_keyword_argument() -> None:
    assert parse_complete("f(a = b)") == call(
        identifier("f", 1),
        binary(
            identifier("a", 3),
            BinaryOperator.EQUAL,
            identifier("b", 7),
        ),
    )


def test_nested_call_is_an_argument_expression() -> None:
    assert parse_complete("outer(inner(10))") == call(
        identifier("outer", 1),
        call(identifier("inner", 7), number(10, 13)),
    )


def test_call_result_can_be_called_again() -> None:
    assert parse_complete("factory()(value)") == call(
        call(identifier("factory", 1)),
        identifier("value", 11),
    )


def test_member_call_uses_ordinary_ast_composition() -> None:
    expression = parse_complete("target.ping()")

    assert expression == call(member(identifier("target", 1), "ping"))
    assert isinstance(expression, CallExpression)
    assert isinstance(expression.callee, MemberExpression)
    assert not hasattr(ars_ast, "MethodCallExpression")


def test_member_access_can_follow_call_result() -> None:
    assert parse_complete("load().status") == member(
        call(identifier("load", 1)),
        "status",
    )


def test_critical_call_member_chain_is_compositional() -> None:
    assert parse_complete("target.tcp(443).open()") == call(
        member(
            call(
                member(identifier("target", 1), "tcp"),
                number(443, 12),
            ),
            "open",
        )
    )


def test_arbitrarily_long_postfix_chain_composes_left_to_right() -> None:
    assert parse_complete("a.b().c.d(1, 2).e()") == call(
        member(
            call(
                member(
                    member(
                        call(member(identifier("a", 1), "b")),
                        "c",
                    ),
                    "d",
                ),
                number(1, 11),
                number(2, 14),
            ),
            "e",
        )
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "(target).ping()",
            call(member(identifier("target", 2), "ping")),
        ),
        (
            "(factory)(value)",
            call(identifier("factory", 2), identifier("value", 11)),
        ),
        (
            "(target.ping)()",
            call(member(identifier("target", 2), "ping")),
        ),
        (
            "(factory())()",
            call(call(identifier("factory", 2))),
        ),
    ],
)
def test_grouping_is_syntax_only_before_postfix(
    source: str, expected: CallExpression
) -> None:
    assert parse_complete(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "-target.value",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=member(identifier("target", 2), "value"),
            ),
        ),
        (
            "-target.ping()",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.MINUS,
                operand=call(member(identifier("target", 2), "ping")),
            ),
        ),
        (
            "not target.ready",
            UnaryExpression(
                line=1,
                column=1,
                operator=UnaryOperator.NOT,
                operand=member(identifier("target", 5), "ready"),
            ),
        ),
    ],
)
def test_postfix_binds_tighter_than_unary(
    source: str, expected: UnaryExpression
) -> None:
    assert parse_complete(source) == expected


def test_postfix_binds_tighter_than_arithmetic() -> None:
    assert parse_complete("a.value + b.value * 2") == binary(
        member(identifier("a", 1), "value"),
        BinaryOperator.ADD,
        binary(
            member(identifier("b", 11), "value"),
            BinaryOperator.MULTIPLY,
            number(2, 21),
        ),
    )


def test_member_expression_composes_with_comparison() -> None:
    assert parse_complete("response.code = 200") == binary(
        member(identifier("response", 1), "code"),
        BinaryOperator.EQUAL,
        number(200, 17),
    )


def test_member_expressions_compose_with_logical_operator() -> None:
    assert parse_complete("target.ready and target.healthy") == binary(
        member(identifier("target", 1), "ready"),
        BinaryOperator.AND,
        member(identifier("target", 18), "healthy"),
    )


def test_member_expression_composes_with_null_coalesce() -> None:
    assert parse_complete("config.timeout ?? 3s") == coalesce(
        member(identifier("config", 1), "timeout"),
        DurationLiteral(line=1, column=19, value="3s"),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "config.start..config.end",
            range_expression(
                member(identifier("config", 1), "start"),
                member(identifier("config", 15), "end"),
            ),
        ),
        (
            "start()..end()",
            range_expression(
                call(identifier("start", 1)),
                call(identifier("end", 10)),
            ),
        ),
    ],
)
def test_postfix_expressions_compose_as_range_endpoints(
    source: str, expected: RangeExpression
) -> None:
    assert parse_complete(source) == expected


def test_call_composes_with_membership() -> None:
    assert parse_complete("port in target.ports()") == binary(
        identifier("port", 1),
        BinaryOperator.IN,
        call(member(identifier("target", 9), "ports")),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            '"hello".length',
            member(StringLiteral(line=1, column=1, value="hello"), "length"),
        ),
        (
            "1(2)",
            call(number(1, 1), number(2, 3)),
        ),
    ],
)
def test_parser_does_not_type_check_postfix_receiver_or_callee(
    source: str, expected: Expression
) -> None:
    assert parse_complete(source) == expected


def test_postfix_position_uses_base_after_explicit_indent_token() -> None:
    parser = parser_for("   target.ping()")

    assert parser.advance().type is TokenType.INDENT
    expression = parser.parse_expression()

    assert isinstance(expression, CallExpression)
    assert (expression.line, expression.column) == (1, 4)
    assert isinstance(expression.callee, MemberExpression)
    assert (expression.callee.line, expression.callee.column) == (1, 4)
    assert parser.current().type is TokenType.DEDENT


@pytest.mark.parametrize(
    ("source", "actual", "line", "column"),
    [
        ("response.", TokenType.EOF, 1, 10),
        ("response.()", TokenType.LPAREN, 1, 10),
        ("response.if", TokenType.IF, 1, 10),
    ],
)
def test_invalid_member_reports_parser_error_without_consuming_member_token(
    source: str,
    actual: TokenType,
    line: int,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected is TokenType.IDENT
    assert error.value.actual is actual
    assert error.value.message == "Expected member name after '.'"
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


def test_leading_dot_has_no_member_or_flag_role() -> None:
    parser = parser_for(".member")
    initial = parser.current()

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.DOT
    assert parser.current() is initial


@pytest.mark.parametrize(
    ("source", "actual", "line", "column", "expected"),
    [
        ("f(", TokenType.EOF, 1, 3, "expression"),
        ("f(1", TokenType.EOF, 1, 4, TokenType.RPAREN),
        ("f(,1)", TokenType.COMMA, 1, 3, "expression"),
        ("f(1,,2)", TokenType.COMMA, 1, 5, "expression"),
        ("f(1,)", TokenType.RPAREN, 1, 5, "expression"),
        ("f(1,\n)", TokenType.RPAREN, 2, 1, "expression"),
        ("f(1 2)", TokenType.NUMBER, 1, 5, TokenType.RPAREN),
        ("f(1, 2", TokenType.EOF, 1, 7, TokenType.RPAREN),
        ("outer(inner(1)", TokenType.EOF, 1, 15, TokenType.RPAREN),
    ],
)
def test_malformed_call_reports_positioned_parser_error(
    source: str,
    actual: TokenType,
    line: int,
    column: int,
    expected: TokenType | str,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == expected
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


def test_specified_multiline_call_uses_delimiter_local_newline_handling() -> None:
    source = 'vacuum(\n    "url",\n    "next"\n)'

    assert parse_complete(source) == call(
        identifier("vacuum", 1),
        StringLiteral(line=2, column=5, value="url"),
        StringLiteral(line=3, column=5, value="next"),
    )


def test_call_newline_handling_does_not_consume_newline_after_call() -> None:
    parser = parser_for("f(\n1\n)\n")

    assert parser.parse_expression() == call(
        identifier("f", 1),
        NumberLiteral(line=2, column=1, value=1),
    )
    assert parser.current().type is TokenType.NEWLINE


def test_newline_without_comma_does_not_separate_arguments() -> None:
    parser = parser_for("f(1\n2)")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected is TokenType.RPAREN
    assert error.value.actual is TokenType.NUMBER
    assert (error.value.line, error.value.column) == (2, 1)
    assert parser.current().type is TokenType.NUMBER


def test_named_flag_syntax_inside_call_remains_unsupported() -> None:
    parser = parser_for("f(.timeout)")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.DOT
    assert parser.current().type is TokenType.DOT


def test_indexing_remains_unconsumed_postfix_syntax() -> None:
    parser = parser_for("values[0]")

    assert parser.parse_expression() == identifier("values", 1)
    assert parser.current().type is TokenType.LBRACKET


def test_list_literal_remains_invalid_expression_start() -> None:
    parser = parser_for("[1]")

    with pytest.raises(ParserError) as error:
        parser.parse_expression()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.LBRACKET
    assert parser.current().type is TokenType.LBRACKET
