import pytest

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    Block,
    CallExpression,
    ConstantDeclaration,
    ExpressionStatement,
    Identifier,
    NullCoalesceExpression,
    NumberLiteral,
    RangeExpression,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


def parser_after_fake_header(source: str) -> Parser:
    parser = Parser(Lexer(source).tokenize())
    header = parser.expect(TokenType.IDENT)
    assert header.value == "header"
    parser.expect(TokenType.COLON)
    return parser


def parse_fake_header_block(source: str) -> tuple[Block, Parser]:
    parser = parser_after_fake_header(source)
    return parser.parse_block(), parser


def test_one_statement_block_uses_indent_position_and_ends_at_eof() -> None:
    block, parser = parse_fake_header_block("header:\n    value: 10")

    assert block == Block(
        line=2,
        column=1,
        statements=(
            AssignmentStatement(
                line=2,
                column=5,
                name="value",
                value=NumberLiteral(line=2, column=12, value=10),
            ),
        ),
    )
    assert parser.current().type is TokenType.EOF


@pytest.mark.parametrize("suffix", ["", "\n", "\n\n\n", "\n    -- final comment"])
def test_block_ending_at_eof_accepts_physical_line_suffixes(suffix: str) -> None:
    block, parser = parse_fake_header_block(
        "header:\n    value: 10" + suffix
    )

    assert len(block.statements) == 1
    assert parser.is_at_end() is True


def test_multiple_block_statements_preserve_type_and_source_order() -> None:
    block, parser = parse_fake_header_block(
        "header:\n"
        "    value: 10\n"
        "    result: value * 2\n"
        "    print(result)"
    )

    assert tuple(type(statement) for statement in block.statements) == (
        AssignmentStatement,
        AssignmentStatement,
        ExpressionStatement,
    )
    assert tuple(statement.line for statement in block.statements) == (2, 3, 4)
    assert block.statements[0].name == "value"
    assert block.statements[1].name == "result"
    assert isinstance(block.statements[1].value, BinaryExpression)
    assert block.statements[1].value.operator is BinaryOperator.MULTIPLY
    assert isinstance(block.statements[2].expression, CallExpression)
    assert parser.is_at_end() is True


def test_constant_and_reference_assignment_are_valid_block_statements() -> None:
    block, _ = parse_fake_header_block(
        "header:\n"
        "    #limit: 10\n"
        "\n"
        "    value: limit"
    )

    declaration, assignment = block.statements
    assert isinstance(declaration, ConstantDeclaration)
    assert declaration.name == "limit"
    assert isinstance(assignment, AssignmentStatement)
    assert isinstance(assignment.value, Identifier)
    assert assignment.value.name == "limit"


@pytest.mark.parametrize(
    ("source", "body_line"),
    [
        ("header:\n\n\n    value: 10", 4),
        ("header:\n    -- comment\n\n    value: 10", 4),
    ],
)
def test_blank_or_comment_lines_before_first_body_statement(
    source: str,
    body_line: int,
) -> None:
    block, parser = parse_fake_header_block(source)

    assert (block.line, block.column) == (body_line, 1)
    assert len(block.statements) == 1
    assert block.statements[0].line == body_line
    assert parser.is_at_end() is True


def test_blank_and_comment_lines_inside_body_create_no_statements() -> None:
    source = (
        "header:\n"
        "    a: 1\n"
        "\n"
        "    -- explanation\n"
        "    -- another\n"
        "\n"
        "    b: 2\n"
        "\n"
        "    -- final body comment\n"
        "\n"
        "next: 3"
    )

    block, parser = parse_fake_header_block(source)

    assert tuple(statement.name for statement in block.statements) == ("a", "b")
    assert tuple(statement.line for statement in block.statements) == (2, 7)
    assert parser.current() == Token(TokenType.IDENT, "next", 11, 1)


def test_parse_block_consumes_dedent_but_not_following_top_level_token() -> None:
    block, parser = parse_fake_header_block(
        "header:\n"
        "    a: 1\n"
        "    b: 2\n"
        "next: 3"
    )

    assert len(block.statements) == 2
    assert parser.current() == Token(TokenType.IDENT, "next", 4, 1)


def test_full_existing_expression_grammar_composes_inside_block() -> None:
    block, parser = parse_fake_header_block(
        "header:\n"
        "    status: target.tcp(443).open()\n"
        "    ports: 1..100 by 2\n"
        "    healthy: response.code = 200\n"
        "    selected: config.timeout ?? 3s"
    )

    status, ports, healthy, selected = block.statements
    assert isinstance(status.value, CallExpression)
    assert isinstance(ports.value, RangeExpression)
    assert isinstance(healthy.value, BinaryExpression)
    assert healthy.value.operator is BinaryOperator.EQUAL
    assert isinstance(selected.value, NullCoalesceExpression)
    assert parser.is_at_end() is True


def test_block_crlf_matches_lf_ast() -> None:
    lf_source = "header:\n    a: 1\n\n    b: 2\n"
    crlf_source = lf_source.replace("\n", "\r\n")

    lf_block, _ = parse_fake_header_block(lf_source)
    crlf_block, _ = parse_fake_header_block(crlf_source)

    assert crlf_block == lf_block


def test_parse_block_requires_post_header_newline() -> None:
    parser = parser_after_fake_header("header: value: 10")

    with pytest.raises(ParserError) as error:
        parser.parse_block()

    assert error.value.expected is TokenType.NEWLINE
    assert error.value.actual is TokenType.IDENT
    assert (error.value.line, error.value.column) == (1, 9)
    assert parser.current().value == "value"


def test_parse_block_requires_indent_after_opening_newlines() -> None:
    parser = parser_after_fake_header("header:\n\nvalue: 10")

    with pytest.raises(ParserError) as error:
        parser.parse_block()

    assert error.value.expected is TokenType.INDENT
    assert error.value.actual is TokenType.IDENT
    assert (error.value.line, error.value.column) == (3, 1)
    assert parser.current().value == "value"


def test_comment_only_content_does_not_form_a_block() -> None:
    parser = parser_after_fake_header(
        "header:\n    -- nothing\n\nnext: 1"
    )

    with pytest.raises(ParserError) as error:
        parser.parse_block()

    assert error.value.expected is TokenType.INDENT
    assert error.value.actual is TokenType.IDENT
    assert (error.value.line, error.value.column) == (4, 1)
    assert parser.current().value == "next"


def test_immediate_dedent_cannot_form_an_empty_block() -> None:
    dedent = Token(TokenType.DEDENT, None, 2, 1)
    parser = Parser(
        [
            Token(TokenType.NEWLINE, "\n", 1, 8),
            Token(TokenType.INDENT, None, 2, 1),
            dedent,
            Token(TokenType.EOF, None, 2, 1),
        ]
    )

    with pytest.raises(ParserError) as error:
        parser.parse_block()

    assert error.value.expected == "statement"
    assert error.value.actual is TokenType.DEDENT
    assert parser.current() is dedent


def test_eof_without_closing_dedent_is_rejected() -> None:
    eof = Token(TokenType.EOF, None, 3, 1)
    parser = Parser(
        [
            Token(TokenType.NEWLINE, "\n", 1, 8),
            Token(TokenType.INDENT, None, 2, 1),
            Token(TokenType.IDENT, "value", 2, 5),
            Token(TokenType.COLON, ":", 2, 10),
            Token(TokenType.NUMBER, 10, 2, 12),
            Token(TokenType.NEWLINE, "\n", 2, 14),
            eof,
        ]
    )

    with pytest.raises(ParserError) as error:
        parser.parse_block()

    assert error.value.expected is TokenType.DEDENT
    assert error.value.actual is TokenType.EOF
    assert (error.value.line, error.value.column) == (3, 1)
    assert parser.current() is eof


def test_unexplained_nested_indent_is_rejected() -> None:
    parser = parser_after_fake_header(
        "header:\n"
        "    a: 1\n"
        "        b: 2"
    )

    with pytest.raises(ParserError) as error:
        parser.parse_block()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.INDENT
    assert (error.value.line, error.value.column) == (3, 1)
    assert parser.current().type is TokenType.INDENT


def test_parse_block_consumes_exactly_one_closing_dedent() -> None:
    inner_dedent = Token(TokenType.DEDENT, None, 3, 1)
    outer_dedent = Token(TokenType.DEDENT, None, 3, 1)
    parser = Parser(
        [
            Token(TokenType.NEWLINE, "\n", 1, 8),
            Token(TokenType.INDENT, None, 2, 1),
            Token(TokenType.IDENT, "value", 2, 5),
            Token(TokenType.COLON, ":", 2, 10),
            Token(TokenType.NUMBER, 10, 2, 12),
            inner_dedent,
            outer_dedent,
            Token(TokenType.EOF, None, 3, 1),
        ]
    )

    block = parser.parse_block()

    assert len(block.statements) == 1
    assert parser.current() is outer_dedent


def test_parse_statement_accepts_but_does_not_consume_dedent_boundary() -> None:
    dedent = Token(TokenType.DEDENT, None, 2, 14)
    parser = Parser(
        [
            Token(TokenType.IDENT, "value", 2, 5),
            Token(TokenType.COLON, ":", 2, 10),
            Token(TokenType.NUMBER, 10, 2, 12),
            dedent,
            Token(TokenType.EOF, None, 2, 14),
        ]
    )

    statement = parser.parse_statement()

    assert isinstance(statement, AssignmentStatement)
    assert parser.current() is dedent


def test_parse_statement_called_at_dedent_still_fails() -> None:
    dedent = Token(TokenType.DEDENT, None, 4, 1)
    parser = Parser([dedent, Token(TokenType.EOF, None, 4, 1)])

    with pytest.raises(ParserError) as error:
        parser.parse_statement()

    assert error.value.expected == "expression"
    assert error.value.actual is TokenType.DEDENT
    assert parser.current() is dedent
