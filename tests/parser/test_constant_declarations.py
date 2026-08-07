import pytest

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    BooleanLiteral,
    CallExpression,
    ConstantDeclaration,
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


def constant(name: str, value: Expression) -> ConstantDeclaration:
    return ConstantDeclaration(
        line=1,
        column=1,
        name=name,
        value=value,
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("#limit: 10", constant("limit", number(10, 9))),
        (
            '#host: "api.example.com"',
            constant(
                "host",
                StringLiteral(line=1, column=8, value="api.example.com"),
            ),
        ),
        (
            "#enabled: true",
            constant(
                "enabled",
                BooleanLiteral(line=1, column=11, value=True),
            ),
        ),
        (
            "#timeout: 3s",
            constant(
                "timeout",
                DurationLiteral(line=1, column=11, value="3s"),
            ),
        ),
        (
            "#threshold: 92.5%",
            constant(
                "threshold",
                PercentageLiteral(line=1, column=13, value="92.5%"),
            ),
        ),
    ],
)
def test_source_lexer_parser_literal_constant_integration(
    source: str,
    expected: ConstantDeclaration,
) -> None:
    statement = parse_statement_complete(source)

    assert statement == expected
    assert isinstance(statement, ConstantDeclaration)
    assert not statement.name.startswith("#")


@pytest.mark.parametrize("name", ["limit", "Limit", "LIMIT"])
def test_constant_declaration_preserves_exact_name(name: str) -> None:
    statement = parse_statement_complete(f"#{name}: 1")

    assert isinstance(statement, ConstantDeclaration)
    assert statement.name == name


def test_constant_position_starts_at_hash_from_lexer_token() -> None:
    parser = parser_for("\n   #limit: 1\n")
    parser.expect(TokenType.NEWLINE)
    parser.expect(TokenType.INDENT)

    statement = parser.parse_statement()

    assert isinstance(statement, ConstantDeclaration)
    assert (statement.line, statement.column) == (2, 4)
    assert statement.name == "limit"
    assert parser.current() == Token(TokenType.NEWLINE, "\n", 2, 13)


def test_constant_rhs_uses_arithmetic_precedence() -> None:
    assert parse_statement_complete("#limit: 5 * 2 + 1") == constant(
        "limit",
        binary(
            binary(
                number(5, 9),
                BinaryOperator.MULTIPLY,
                number(2, 13),
            ),
            BinaryOperator.ADD,
            number(1, 17),
        ),
    )


def test_constant_rhs_accepts_postfix_call_expression() -> None:
    assert parse_statement_complete("#status: target.status()") == constant(
        "status",
        call(member(identifier("target", 10), "status")),
    )


def test_constant_rhs_accepts_stepped_range() -> None:
    assert parse_statement_complete("#ports: 1..100 by 2") == constant(
        "ports",
        RangeExpression(
            line=1,
            column=9,
            start=number(1, 9),
            end=number(100, 12),
            step=number(2, 19),
        ),
    )


def test_constant_rhs_accepts_null_coalescing_expression() -> None:
    left = member(identifier("config", 11), "timeout")
    assert parse_statement_complete(
        "#timeout: config.timeout ?? 3s"
    ) == constant(
        "timeout",
        NullCoalesceExpression(
            line=left.line,
            column=left.column,
            left=left,
            right=DurationLiteral(line=1, column=29, value="3s"),
        ),
    )


def test_constant_rhs_accepts_equality_expression() -> None:
    assert parse_statement_complete(
        "#healthy: response.code = 200"
    ) == constant(
        "healthy",
        binary(
            member(identifier("response", 11), "code"),
            BinaryOperator.EQUAL,
            number(200, 27),
        ),
    )


def test_constant_assignment_and_equality_statement_are_distinct() -> None:
    constant_statement = parse_statement_complete("#limit: 10")
    assignment_statement = parse_statement_complete("limit: 10")
    equality_statement = parse_statement_complete("limit = 10")

    assert constant_statement == constant("limit", number(10, 9))
    assert isinstance(constant_statement, ConstantDeclaration)

    assert assignment_statement == AssignmentStatement(
        line=1,
        column=1,
        name="limit",
        value=number(10, 8),
    )
    assert isinstance(assignment_statement, AssignmentStatement)

    assert equality_statement == ExpressionStatement(
        line=1,
        column=1,
        expression=binary(
            identifier("limit", 1),
            BinaryOperator.EQUAL,
            number(10, 9),
        ),
    )
    assert isinstance(equality_statement, ExpressionStatement)


def test_constant_reference_uses_ordinary_identifier() -> None:
    statement = parse_statement_complete("value: limit")

    assert statement == AssignmentStatement(
        line=1,
        column=1,
        name="value",
        value=identifier("limit", 8),
    )
    assert isinstance(statement.value, Identifier)
    assert statement.value.name == "limit"


def test_constant_identifier_is_not_an_expression_reference() -> None:
    parser = parser_for("value: #limit")

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.CONSTANT_IDENT
    assert (error.value.line, error.value.column) == (1, 8)
    assert parser.current().type is TokenType.CONSTANT_IDENT


@pytest.mark.parametrize(
    ("source", "expected", "actual", "line", "column"),
    [
        ("#limit", TokenType.COLON, TokenType.EOF, 1, 7),
        ("#limit 10", TokenType.COLON, TokenType.NUMBER, 1, 8),
        ("#limit:", "expression", TokenType.EOF, 1, 8),
        ("#limit:\nvalue", "expression", TokenType.NEWLINE, 1, 8),
        ("#limit = 10", TokenType.COLON, TokenType.EQ, 1, 8),
    ],
)
def test_invalid_constant_declaration_reports_parser_error(
    source: str,
    expected: TokenType | str,
    actual: TokenType,
    line: int,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == expected
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


@pytest.mark.parametrize(
    ("source", "actual", "column"),
    [
        ("#limit: 10 20", TokenType.NUMBER, 12),
        ("#a: b: c", TokenType.COLON, 6),
    ],
)
def test_constant_statement_boundary_rejects_trailing_syntax(
    source: str,
    actual: TokenType,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "NEWLINE, DEDENT, or EOF"
    assert error.value.actual is actual
    assert error.value.message == (
        "Expected NEWLINE, DEDENT, or EOF after statement"
    )
    assert (error.value.line, error.value.column) == (1, column)
    assert parser.current().type is actual


def test_constant_declaration_leaves_newline_current() -> None:
    parser = parser_for("#limit: 10\nvalue: 5")

    assert parser.parse_statement() == constant("limit", number(10, 9))
    assert parser.current() == Token(TokenType.NEWLINE, "\n", 1, 11)


def test_eof_is_valid_unconsumed_constant_boundary() -> None:
    parser = parser_for("#limit: 10")

    assert isinstance(parser.parse_statement(), ConstantDeclaration)
    assert parser.current().type is TokenType.EOF
    assert parser.is_at_end() is True


def test_keyword_shaped_constant_obeys_existing_lexer_contract() -> None:
    statement = parse_statement_complete("#if: 10")

    assert statement == constant("if", number(10, 6))
