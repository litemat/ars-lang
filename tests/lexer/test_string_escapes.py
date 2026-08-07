import pytest

from ars.lexer import (
    InvalidEscapeSequenceError,
    Lexer,
    LexerError,
    UnterminatedStringError,
)
from ars.tokens import Token, TokenType


@pytest.mark.parametrize(
    ("source", "value"),
    [
        (r'"line1\nline2"', "line1\nline2"),
        (r"'line1\nline2'", "line1\nline2"),
        (r'"key\tvalue"', "key\tvalue"),
        (r"'key\tvalue'", "key\tvalue"),
        (r'"a\rb"', "a\rb"),
        (r"'a\rb'", "a\rb"),
        (r'"\\"', "\\"),
        (r"'\\'", "\\"),
    ],
)
def test_control_and_backslash_escapes_decode_in_both_string_styles(
    source: str, value: str
) -> None:
    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, value, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_escaped_single_quote_does_not_close_single_quoted_string() -> None:
    source = r"'it\'s working'"

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, "it's working", 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_escaped_double_quote_does_not_close_double_quoted_string() -> None:
    source = r'"say \"hello\""'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, 'say "hello"', 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


@pytest.mark.parametrize(
    ("source", "value"),
    [
        ("\"single: \\'\"", "single: '"),
        ("'double: \\\"'", 'double: "'),
    ],
)
def test_quote_escapes_are_available_with_the_opposite_delimiter(
    source: str, value: str
) -> None:
    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, value, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_multiple_escapes_decode_in_source_order() -> None:
    source = r'"a\tb\nc\\d\rend"'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, "a\tb\nc\\d\rend", 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_escaped_backslash_does_not_start_a_second_escape() -> None:
    source = r'"c:\\temp"'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, "c:\\temp", 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_decoded_newline_does_not_emit_newline_or_start_comment_scanning() -> None:
    source = r'"-- text\nnext"'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, "-- text\nnext", 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_token_after_escaped_string_uses_source_column() -> None:
    source = r'"a\nb" next'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, "a\nb", 1, 1),
        Token(TokenType.IDENT, "next", 1, 8),
        Token(TokenType.EOF, None, 1, 12),
    ]


@pytest.mark.parametrize("escaped", ["q", "x", "u", "U", "N", "0", "1"])
def test_unknown_escape_is_a_lexer_error_at_the_source_backslash(
    escaped: str,
) -> None:
    source = f'"ab\\{escaped}cd"'

    with pytest.raises(InvalidEscapeSequenceError) as error:
        Lexer(source).tokenize()

    assert isinstance(error.value, LexerError)
    assert error.value.character == "\\"
    assert error.value.escape_sequence == f"\\{escaped}"
    assert error.value.line == 1
    assert error.value.column == 4
    assert str(error.value) == (
        f"Invalid escape sequence \\{escaped} at line 1, column 4"
    )


def test_invalid_escape_after_physical_newline_uses_its_source_position() -> None:
    source = '\n  "ab\\q"'

    with pytest.raises(InvalidEscapeSequenceError) as error:
        Lexer(source).tokenize()

    assert error.value.line == 2
    assert error.value.column == 6


@pytest.mark.parametrize(
    ("source", "delimiter"),
    [('"hello\\', '"'), ("'hello\\", "'")],
)
def test_backslash_at_eof_fails_as_unterminated_string(
    source: str, delimiter: str
) -> None:
    with pytest.raises(UnterminatedStringError) as error:
        Lexer(source).tokenize()

    assert error.value.character == delimiter
    assert error.value.line == 1
    assert error.value.column == 1


@pytest.mark.parametrize(
    "source",
    [
        '"hello\\\nworld"',
        '"hello\\\r\nworld"',
        "'hello\\\nworld'",
        "'hello\\\r\nworld'",
    ],
)
def test_backslash_before_physical_newline_does_not_continue_string(
    source: str,
) -> None:
    with pytest.raises(UnterminatedStringError):
        Lexer(source).tokenize()


@pytest.mark.parametrize("source", ['"hello\nworld"', "'hello\r\nworld'"])
def test_unescaped_physical_newline_remains_invalid(source: str) -> None:
    with pytest.raises(UnterminatedStringError):
        Lexer(source).tokenize()


def test_raw_string_prefix_is_not_special() -> None:
    source = r'r"hello\n"'

    assert Lexer(source).tokenize() == [
        Token(TokenType.IDENT, "r", 1, 1),
        Token(TokenType.STRING, "hello\n", 1, 2),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]
