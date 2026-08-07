import pytest

import ars.ast as ars_ast
from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    BooleanLiteral,
    CallExpression,
    DurationLiteral,
    Expression,
    ExpressionStatement,
    Identifier,
    MemberExpression,
    NullCoalesceExpression,
    NumberLiteral,
    PercentageLiteral,
    RangeExpression,
    Statement,
    StringLiteral,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


def parser_for(source: str) -> Parser:
    return Parser(Lexer(source).tokenize())


def parse_statement_complete(source: str) -> Statement:
    parser = parser_for(source)
    statement = parser.parse_statement()
    assert parser.is_at_end() is True
    return statement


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


def assignment(name: str, value: Expression) -> AssignmentStatement:
    return AssignmentStatement(
        line=1,
        column=1,
        name=name,
        value=value,
    )


def expression_statement(expression: Expression) -> ExpressionStatement:
    return ExpressionStatement(
        line=expression.line,
        column=expression.column,
        expression=expression,
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("value: 10", assignment("value", number(10, 8))),
        (
            'name: "ARS"',
            assignment(
                "name",
                StringLiteral(line=1, column=7, value="ARS"),
            ),
        ),
        (
            "enabled: true",
            assignment(
                "enabled",
                BooleanLiteral(line=1, column=10, value=True),
            ),
        ),
        (
            "timeout: 3s",
            assignment(
                "timeout",
                DurationLiteral(line=1, column=10, value="3s"),
            ),
        ),
        (
            "usage: 92.5%",
            assignment(
                "usage",
                PercentageLiteral(line=1, column=8, value="92.5%"),
            ),
        ),
    ],
)
def test_source_lexer_parser_literal_assignment_integration(
    source: str, expected: AssignmentStatement
) -> None:
    statement = parse_statement_complete(source)

    assert statement == expected
    assert isinstance(statement, AssignmentStatement)


@pytest.mark.parametrize("name", ["value", "Value", "VALUE"])
def test_assignment_preserves_exact_name(name: str) -> None:
    statement = parse_statement_complete(f"{name}: 1")

    assert isinstance(statement, AssignmentStatement)
    assert statement.name == name


def test_assignment_rhs_uses_arithmetic_expression_parser() -> None:
    assert parse_statement_complete("result: value * 2") == assignment(
        "result",
        binary(
            identifier("value", 9),
            BinaryOperator.MULTIPLY,
            number(2, 17),
        ),
    )


def test_assignment_rhs_uses_postfix_expression_parser() -> None:
    assert parse_statement_complete("result: target.ping()") == assignment(
        "result",
        call(member(identifier("target", 9), "ping")),
    )


def test_assignment_rhs_accepts_member_expression() -> None:
    assert parse_statement_complete("status: response.code") == assignment(
        "status",
        member(identifier("response", 9), "code"),
    )


def test_assignment_rhs_accepts_range_with_step() -> None:
    assert parse_statement_complete("ports: 1..100 by 2") == assignment(
        "ports",
        RangeExpression(
            line=1,
            column=8,
            start=number(1, 8),
            end=number(100, 11),
            step=number(2, 18),
        ),
    )


def test_assignment_rhs_accepts_null_coalescing_expression() -> None:
    left = member(identifier("config", 10), "timeout")
    assert parse_statement_complete(
        "timeout: config.timeout ?? 3s"
    ) == assignment(
        "timeout",
        NullCoalesceExpression(
            line=left.line,
            column=left.column,
            left=left,
            right=DurationLiteral(line=1, column=28, value="3s"),
        ),
    )


def test_assignment_rhs_equality_remains_binary_expression() -> None:
    assert parse_statement_complete(
        "healthy: response.code = 200"
    ) == assignment(
        "healthy",
        binary(
            member(identifier("response", 10), "code"),
            BinaryOperator.EQUAL,
            number(200, 26),
        ),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            'print("hello")',
            expression_statement(
                call(
                    identifier("print", 1),
                    StringLiteral(line=1, column=7, value="hello"),
                )
            ),
        ),
        (
            "target.ping()",
            expression_statement(
                call(member(identifier("target", 1), "ping"))
            ),
        ),
        (
            "target.tcp(443).open()",
            expression_statement(
                call(
                    member(
                        call(
                            member(identifier("target", 1), "tcp"),
                            number(443, 12),
                        ),
                        "open",
                    )
                )
            ),
        ),
        (
            "1 + 2",
            expression_statement(
                binary(number(1, 1), BinaryOperator.ADD, number(2, 5))
            ),
        ),
    ],
)
def test_source_lexer_parser_expression_statement_integration(
    source: str, expected: ExpressionStatement
) -> None:
    statement = parse_statement_complete(source)

    assert statement == expected
    assert isinstance(statement, ExpressionStatement)


def test_colon_is_assignment_but_equals_is_equality_expression_statement() -> None:
    colon_statement = parse_statement_complete("value: 10")
    equals_statement = parse_statement_complete("value = 10")

    assert isinstance(colon_statement, AssignmentStatement)
    assert colon_statement.name == "value"
    assert colon_statement.value == number(10, 8)

    assert equals_statement == expression_statement(
        binary(
            identifier("value", 1),
            BinaryOperator.EQUAL,
            number(10, 9),
        )
    )
    assert isinstance(equals_statement, ExpressionStatement)
    assert isinstance(equals_statement.expression, BinaryExpression)
    assert equals_statement.expression.operator is BinaryOperator.EQUAL


def test_assignment_leaves_newline_current() -> None:
    parser = parser_for("value: 10\nnext: 20")

    assert parser.parse_statement() == assignment("value", number(10, 8))
    assert parser.current() == Token(TokenType.NEWLINE, "\n", 1, 10)


def test_expression_statement_leaves_newline_current() -> None:
    parser = parser_for('print("hello")\nnext')

    statement = parser.parse_statement()

    assert isinstance(statement, ExpressionStatement)
    assert parser.current() == Token(TokenType.NEWLINE, "\n", 1, 15)


def test_eof_is_a_valid_unconsumed_statement_boundary() -> None:
    parser = parser_for("value: 10")

    assert isinstance(parser.parse_statement(), AssignmentStatement)
    assert parser.current().type is TokenType.EOF
    assert parser.is_at_end() is True


@pytest.mark.parametrize(
    ("source", "actual", "line", "column"),
    [
        ("value:", TokenType.EOF, 1, 7),
        ("value:\nnext", TokenType.NEWLINE, 1, 7),
    ],
)
def test_missing_assignment_rhs_reports_parser_error(
    source: str,
    actual: TokenType,
    line: int,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "expression"
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


@pytest.mark.parametrize(
    ("source", "actual", "line", "column"),
    [
        ("value: 10 20", TokenType.NUMBER, 1, 11),
        ("response.code: 200", TokenType.COLON, 1, 14),
        ("a: b: c", TokenType.COLON, 1, 5),
        ("values[0]", TokenType.LBRACKET, 1, 7),
        ("factory(): value", TokenType.COLON, 1, 10),
        ("(thing): value", TokenType.COLON, 1, 8),
        ("value: values[0]", TokenType.LBRACKET, 1, 14),
    ],
)
def test_statement_boundary_rejects_unsupported_trailing_syntax(
    source: str,
    actual: TokenType,
    line: int,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "NEWLINE or EOF"
    assert error.value.actual is actual
    assert error.value.message == "Expected NEWLINE or EOF after statement"
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


def test_constant_identifier_statement_remains_unsupported() -> None:
    parser = parser_for("#timeout: 3s")
    initial = parser.current()

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.CONSTANT_IDENT
    assert parser.current() is initial
    assert not hasattr(ars_ast, "ConstantDeclaration")


@pytest.mark.parametrize(
    ("token_type", "value"),
    [
        (TokenType.NEWLINE, "\n"),
        (TokenType.EOF, None),
        (TokenType.INDENT, None),
        (TokenType.DEDENT, None),
    ],
)
def test_statement_boundary_tokens_are_not_statements(
    token_type: TokenType, value: object
) -> None:
    token = Token(token_type, value, 4, 9)
    tokens = [token] if token_type is TokenType.EOF else [
        token,
        Token(TokenType.EOF, None, 4, 10),
    ]
    parser = Parser(tokens)

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "expression"
    assert error.value.actual is token_type
    assert parser.current() is token


@pytest.mark.parametrize("source", ["if", "func", "return"])
def test_future_keyword_statements_remain_unsupported(source: str) -> None:
    parser = parser_for(source)
    initial = parser.current()

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "expression"
    assert parser.current() is initial


def test_parse_expression_keeps_partial_composition_behavior() -> None:
    parser = parser_for("values[0]")

    assert parser.parse_expression() == identifier("values", 1)
    assert parser.current().type is TokenType.LBRACKET


def test_program_and_block_parsing_are_not_implemented() -> None:
    assert not hasattr(Parser, "parse_program")
    assert not hasattr(ars_ast, "ConstantDeclaration")
