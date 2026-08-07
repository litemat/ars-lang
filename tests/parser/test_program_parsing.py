import pytest

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    CallExpression,
    ConstantDeclaration,
    ExpressionStatement,
    Identifier,
    NullCoalesceExpression,
    NumberLiteral,
    Program,
    RangeExpression,
    Statement,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


def parser_for(source: str) -> Parser:
    return Parser(Lexer(source).tokenize())


def parse_program_complete(source: str) -> Program:
    parser = parser_for(source)
    program = parser.parse_program()
    assert parser.current().type is TokenType.EOF
    assert parser.is_at_end() is True
    return program


def number(value: int | float, line: int, column: int) -> NumberLiteral:
    return NumberLiteral(line=line, column=column, value=value)


@pytest.mark.parametrize("source", ["", "   ", "\n\n\n", "  \n    \n"])
def test_empty_and_blank_only_sources_produce_empty_program(source: str) -> None:
    program = parse_program_complete(source)

    assert program == Program(line=1, column=1, statements=())
    assert isinstance(program.statements, tuple)


@pytest.mark.parametrize(
    "source",
    [
        "-- comment",
        "-- comment\n-- another comment\n",
        "  -- comment\r\n\t-- another comment",
    ],
)
def test_comment_only_source_produces_empty_program(source: str) -> None:
    program = parse_program_complete(source)

    assert program.statements == ()


def test_leading_blank_lines_preserve_program_and_statement_positions() -> None:
    program = parse_program_complete("\n\nvalue: 10")

    assert (program.line, program.column) == (1, 1)
    assert program.statements == (
        AssignmentStatement(
            line=3,
            column=1,
            name="value",
            value=number(10, 3, 8),
        ),
    )


def test_trailing_blank_lines_do_not_create_statements() -> None:
    without_final_newline = parse_program_complete("value: 10")
    with_trailing_blanks = parse_program_complete("value: 10\n\n\n")

    assert with_trailing_blanks == without_final_newline
    assert len(with_trailing_blanks.statements) == 1


def test_blank_and_comment_lines_between_statements_preserve_order() -> None:
    program = parse_program_complete(
        "a: 1\n\n-- explanation\n-- another\n\nb: 2"
    )

    assert tuple(statement.name for statement in program.statements) == ("a", "b")
    assert tuple(statement.line for statement in program.statements) == (1, 6)
    assert all(
        isinstance(statement, AssignmentStatement)
        for statement in program.statements
    )


@pytest.mark.parametrize(
    ("source", "statement_type"),
    [
        ("value: 10", AssignmentStatement),
        ("#limit: 10", ConstantDeclaration),
        ('print("hello")', ExpressionStatement),
    ],
)
def test_single_statement_programs(
    source: str,
    statement_type: type[Statement],
) -> None:
    program = parse_program_complete(source)

    assert len(program.statements) == 1
    assert isinstance(program.statements[0], statement_type)


def test_mixed_program_preserves_statement_type_and_source_order() -> None:
    source = (
        "#limit: 10\n"
        "\n"
        "value: 5\n"
        "result: value * 2\n"
        "\n"
        "print(result)"
    )

    program = parse_program_complete(source)

    assert isinstance(program.statements, tuple)
    assert tuple(type(statement) for statement in program.statements) == (
        ConstantDeclaration,
        AssignmentStatement,
        AssignmentStatement,
        ExpressionStatement,
    )
    assert tuple(statement.line for statement in program.statements) == (1, 3, 4, 6)
    assert program.statements[0].name == "limit"
    assert program.statements[1].name == "value"
    assert program.statements[2].name == "result"
    assert isinstance(program.statements[2].value, BinaryExpression)
    assert program.statements[2].value.operator is BinaryOperator.MULTIPLY
    assert isinstance(program.statements[3].expression, CallExpression)


def test_equality_assignment_and_constant_categories_remain_distinct() -> None:
    program = parse_program_complete(
        "#limit: 10\n"
        "limit: 5\n"
        "check: limit = 10\n"
        "limit = 10"
    )

    constant, assignment, equality_assignment, equality_statement = (
        program.statements
    )
    assert isinstance(constant, ConstantDeclaration)
    assert isinstance(assignment, AssignmentStatement)
    assert isinstance(equality_assignment, AssignmentStatement)
    assert isinstance(equality_assignment.value, BinaryExpression)
    assert equality_assignment.value.operator is BinaryOperator.EQUAL
    assert isinstance(equality_statement, ExpressionStatement)
    assert isinstance(equality_statement.expression, BinaryExpression)
    assert equality_statement.expression.operator is BinaryOperator.EQUAL


def test_constant_followed_by_same_name_assignment_is_syntactically_valid() -> None:
    program = parse_program_complete("#limit: 10\nlimit: 5")

    assert tuple(type(statement) for statement in program.statements) == (
        ConstantDeclaration,
        AssignmentStatement,
    )


def test_lf_and_crlf_programs_produce_equivalent_ast() -> None:
    lf_source = "#limit: 10\n\nvalue: 5\nprint(value)\n"
    crlf_source = lf_source.replace("\n", "\r\n")

    assert parse_program_complete(crlf_source) == parse_program_complete(lf_source)


def test_realistic_program_uses_complete_existing_statement_grammar() -> None:
    source = (
        "#timeout: 3s\n"
        "#limit: 10\n"
        "\n"
        'host: "api.example.com"\n'
        "ports: 1..100 by 2\n"
        "\n"
        "healthy: response.code = 200\n"
        "selected: config.timeout ?? timeout\n"
        "\n"
        "print(host)\n"
        "target.tcp(443).open()"
    )

    program = parse_program_complete(source)

    assert tuple(type(statement) for statement in program.statements) == (
        ConstantDeclaration,
        ConstantDeclaration,
        AssignmentStatement,
        AssignmentStatement,
        AssignmentStatement,
        AssignmentStatement,
        ExpressionStatement,
        ExpressionStatement,
    )
    assert tuple(
        statement.name
        for statement in program.statements
        if isinstance(statement, (ConstantDeclaration, AssignmentStatement))
    ) == (
        "timeout",
        "limit",
        "host",
        "ports",
        "healthy",
        "selected",
    )
    assert isinstance(program.statements[3].value, RangeExpression)
    assert isinstance(program.statements[4].value, BinaryExpression)
    assert program.statements[4].value.operator is BinaryOperator.EQUAL
    assert isinstance(program.statements[5].value, NullCoalesceExpression)
    assert isinstance(program.statements[5].value.right, Identifier)
    assert program.statements[5].value.right.name == "timeout"
    assert all(
        isinstance(statement.expression, CallExpression)
        for statement in program.statements[6:]
    )


def test_parse_statement_still_leaves_newline_for_its_caller() -> None:
    parser = parser_for("a: 1\nb: 2")

    statement = parser.parse_statement()

    assert isinstance(statement, AssignmentStatement)
    assert parser.current() == Token(TokenType.NEWLINE, "\n", 1, 5)


@pytest.mark.parametrize(
    ("source", "expected", "actual", "line", "column"),
    [
        ("a: 1 b: 2", "NEWLINE, DEDENT, or EOF", TokenType.IDENT, 1, 6),
        ("a: 1\nb:\nc: 3", "expression", TokenType.NEWLINE, 2, 3),
        (
            "values[0]\nnext: 10",
            "NEWLINE, DEDENT, or EOF",
            TokenType.LBRACKET,
            1,
            7,
        ),
        ("a: b: c", "NEWLINE, DEDENT, or EOF", TokenType.COLON, 1, 5),
        ("value: 1 +\n2", "expression", TokenType.NEWLINE, 1, 11),
    ],
)
def test_malformed_program_fails_without_recovery(
    source: str,
    expected: str,
    actual: TokenType,
    line: int,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == expected
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


def test_unexpected_top_level_indent_is_not_skipped() -> None:
    parser = parser_for("\n  value: 10")

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.INDENT
    assert (error.value.line, error.value.column) == (2, 1)
    assert parser.current().type is TokenType.INDENT


def test_unexpected_top_level_dedent_is_not_skipped() -> None:
    dedent = Token(TokenType.DEDENT, None, 4, 1)
    parser = Parser([dedent, Token(TokenType.EOF, None, 4, 1)])

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.DEDENT
    assert parser.current() is dedent


def test_dedent_after_top_level_statement_remains_invalid() -> None:
    dedent = Token(TokenType.DEDENT, None, 1, 5)
    parser = Parser(
        [
            Token(TokenType.IDENT, "a", 1, 1),
            Token(TokenType.COLON, ":", 1, 2),
            Token(TokenType.NUMBER, 1, 1, 4),
            dedent,
            Token(TokenType.EOF, None, 1, 5),
        ]
    )

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.DEDENT
    assert parser.current() is dedent


def test_if_block_remains_unsupported() -> None:
    parser = parser_for('if ready:\n    print("yes")')

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.IF
    assert (error.value.line, error.value.column) == (1, 1)
