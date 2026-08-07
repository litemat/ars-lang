import pytest

from ars.lexer import Lexer, LexerError
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


IDENT = Token(TokenType.IDENT, "value", 1, 1)
COLON = Token(TokenType.COLON, ":", 1, 6)
NUMBER = Token(TokenType.NUMBER, 10, 1, 8)
EOF = Token(TokenType.EOF, None, 1, 10)


def token_stream() -> list[Token]:
    return [IDENT, COLON, NUMBER, EOF]


def test_initial_current_is_first_token_and_does_not_consume() -> None:
    parser = Parser(token_stream())

    assert parser.current() is IDENT
    assert parser.current() is IDENT
    assert parser.current() is IDENT


def test_peek_supports_default_zero_and_positive_offsets_without_consuming() -> None:
    parser = Parser(token_stream())

    assert parser.peek(0) is IDENT
    assert parser.peek() is COLON
    assert parser.peek(2) is NUMBER
    assert parser.peek(3) is EOF
    assert parser.current() is IDENT


@pytest.mark.parametrize("offset", [4, 10, 100])
def test_peek_beyond_stream_returns_final_eof(offset: int) -> None:
    parser = Parser(token_stream())

    assert parser.peek(offset) is EOF
    assert parser.current() is IDENT


@pytest.mark.parametrize("offset", [-1, -10])
def test_negative_peek_fails_without_python_negative_indexing(offset: int) -> None:
    parser = Parser(token_stream())

    with pytest.raises(ValueError, match="cannot be negative"):
        parser.peek(offset)

    assert parser.current() is IDENT


def test_empty_token_sequence_fails_clearly() -> None:
    with pytest.raises(ValueError, match="at least one token"):
        Parser([])


def test_advance_returns_old_current_and_moves_once() -> None:
    parser = Parser(token_stream())

    assert parser.advance() is IDENT
    assert parser.current() is COLON
    assert parser.advance() is COLON
    assert parser.current() is NUMBER


def test_repeated_advance_returns_stream_in_order() -> None:
    parser = Parser(token_stream())

    assert [parser.advance() for _ in range(4)] == [IDENT, COLON, NUMBER, EOF]
    assert parser.current() is EOF


def test_advance_at_eof_is_idempotent() -> None:
    parser = Parser([EOF])

    assert parser.advance() is EOF
    assert parser.advance() is EOF
    assert parser.advance() is EOF
    assert parser.current() is EOF


def test_peek_at_eof_is_idempotent() -> None:
    parser = Parser([EOF])

    assert parser.peek(0) is EOF
    assert parser.peek() is EOF
    assert parser.peek(100) is EOF
    assert parser.current() is EOF


def test_check_reports_type_without_consuming() -> None:
    parser = Parser(token_stream())

    assert parser.check(TokenType.IDENT) is True
    assert parser.check(TokenType.NUMBER) is False
    assert parser.current() is IDENT


def test_match_success_consumes_exactly_one_token() -> None:
    parser = Parser(token_stream())

    assert parser.match(TokenType.IDENT) is True
    assert parser.current() is COLON


def test_match_failure_consumes_nothing() -> None:
    parser = Parser(token_stream())

    assert parser.match(TokenType.NUMBER) is False
    assert parser.current() is IDENT


@pytest.mark.parametrize(
    ("token", "matching_type"),
    [
        (Token(TokenType.TRUE, True, 1, 1), TokenType.TRUE),
        (Token(TokenType.FALSE, False, 1, 1), TokenType.FALSE),
    ],
)
def test_match_accepts_multiple_token_types(
    token: Token, matching_type: TokenType
) -> None:
    eof = Token(TokenType.EOF, None, 1, 6)
    parser = Parser([token, eof])

    assert parser.match(TokenType.TRUE, TokenType.FALSE) is True
    assert token.type is matching_type
    assert parser.current() is eof


def test_expect_success_returns_token_and_advances_once() -> None:
    parser = Parser(token_stream())

    assert parser.expect(TokenType.IDENT) is IDENT
    assert parser.current() is COLON


def test_expect_failure_has_expected_actual_and_position() -> None:
    parser = Parser([NUMBER, EOF])

    with pytest.raises(ParserError) as error:
        parser.expect(TokenType.COLON)

    assert error.value.token is NUMBER
    assert error.value.expected is TokenType.COLON
    assert error.value.actual is TokenType.NUMBER
    assert error.value.line == 1
    assert error.value.column == 8
    assert str(error.value) == (
        "Expected COLON, found NUMBER at line 1, column 8"
    )
    assert parser.current() is NUMBER


def test_custom_expect_message_preserves_structured_diagnostic() -> None:
    parser = Parser([NUMBER, EOF])

    with pytest.raises(ParserError) as error:
        parser.expect(TokenType.COLON, "Expected ':' after condition")

    assert error.value.message == "Expected ':' after condition"
    assert error.value.expected is TokenType.COLON
    assert error.value.actual is TokenType.NUMBER
    assert (error.value.line, error.value.column) == (1, 8)
    assert str(error.value) == (
        "Expected ':' after condition at line 1, column 8"
    )


def test_parser_error_is_distinct_from_lexer_error() -> None:
    assert not issubclass(ParserError, LexerError)


def test_expect_non_eof_at_eof_reports_eof_position() -> None:
    parser = Parser([EOF])

    with pytest.raises(ParserError) as error:
        parser.expect(TokenType.RPAREN)

    assert error.value.token is EOF
    assert error.value.actual is TokenType.EOF
    assert (error.value.line, error.value.column) == (1, 10)
    assert parser.is_at_end() is True


def test_expect_eof_succeeds_and_remains_at_eof() -> None:
    parser = Parser([EOF])

    assert parser.expect(TokenType.EOF) is EOF
    assert parser.current() is EOF
    assert parser.is_at_end() is True


def test_is_at_end_changes_only_when_eof_becomes_current() -> None:
    parser = Parser([IDENT, EOF])

    assert parser.is_at_end() is False
    parser.advance()
    assert parser.is_at_end() is True


def test_newline_indent_and_dedent_remain_visible() -> None:
    tokens = [
        IDENT,
        Token(TokenType.NEWLINE, "\n", 1, 6),
        Token(TokenType.INDENT, None, 2, 1),
        Token(TokenType.IDENT, "nested", 2, 5),
        Token(TokenType.NEWLINE, "\n", 2, 11),
        Token(TokenType.DEDENT, None, 3, 1),
        Token(TokenType.EOF, None, 3, 1),
    ]
    parser = Parser(tokens)

    assert [parser.advance().type for _ in range(6)] == [
        TokenType.IDENT,
        TokenType.NEWLINE,
        TokenType.INDENT,
        TokenType.IDENT,
        TokenType.NEWLINE,
        TokenType.DEDENT,
    ]
    assert parser.current().type is TokenType.EOF


def test_empty_source_lexer_integration_starts_at_eof() -> None:
    parser = Parser(Lexer("").tokenize())

    assert parser.is_at_end() is True
    assert parser.current().type is TokenType.EOF
    assert parser.advance().type is TokenType.EOF
    assert parser.peek(100).type is TokenType.EOF


def test_lexer_integration_exposes_tokens_without_parsing_grammar() -> None:
    parser = Parser(Lexer("value: 10").tokenize())

    assert [parser.advance().type for _ in range(3)] == [
        TokenType.IDENT,
        TokenType.COLON,
        TokenType.NUMBER,
    ]
    assert parser.current().type is TokenType.EOF


def test_parser_instances_have_isolated_cursor_state() -> None:
    first = Parser([IDENT, EOF])
    second_number = Token(TokenType.NUMBER, 2, 4, 3)
    second_eof = Token(TokenType.EOF, None, 4, 4)
    second = Parser([second_number, second_eof])

    assert first.advance() is IDENT
    assert first.current() is EOF
    assert second.current() is second_number
    assert second.is_at_end() is False


def test_parser_isolated_from_caller_token_list_mutation() -> None:
    tokens = token_stream()
    parser = Parser(tokens)

    tokens.clear()
    tokens.extend([EOF])

    assert parser.current() is IDENT
    assert parser.peek() is COLON
