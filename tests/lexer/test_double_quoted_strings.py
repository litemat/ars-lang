import pytest

from ars.lexer import Lexer, LexerError, UnterminatedStringError
from ars.tokens import Token, TokenType


def test_basic_double_quoted_string() -> None:
    assert Lexer('"hello"').tokenize() == [
        Token(TokenType.STRING, "hello", 1, 1),
        Token(TokenType.EOF, None, 1, 8),
    ]


def test_empty_double_quoted_string() -> None:
    assert Lexer('""').tokenize() == [
        Token(TokenType.STRING, "", 1, 1),
        Token(TokenType.EOF, None, 1, 3),
    ]


def test_internal_whitespace_is_preserved() -> None:
    assert Lexer('"  hello   world  "').tokenize() == [
        Token(TokenType.STRING, "  hello   world  ", 1, 1),
        Token(TokenType.EOF, None, 1, 20),
    ]


def test_double_quoted_string_after_leading_whitespace_preserves_position() -> None:
    assert Lexer('   "hello"').tokenize() == [
        Token(TokenType.INDENT, None, 1, 1),
        Token(TokenType.STRING, "hello", 1, 4),
        Token(TokenType.DEDENT, None, 1, 11),
        Token(TokenType.EOF, None, 1, 11),
    ]


def test_multiple_double_quoted_strings_are_separate_tokens() -> None:
    assert Lexer('"one" "two" "three"').tokenize() == [
        Token(TokenType.STRING, "one", 1, 1),
        Token(TokenType.STRING, "two", 1, 7),
        Token(TokenType.STRING, "three", 1, 13),
        Token(TokenType.EOF, None, 1, 20),
    ]


def test_mixed_delimiters_share_string_token_semantics() -> None:
    assert Lexer("'one' \"two\" 'three'").tokenize() == [
        Token(TokenType.STRING, "one", 1, 1),
        Token(TokenType.STRING, "two", 1, 7),
        Token(TokenType.STRING, "three", 1, 13),
        Token(TokenType.EOF, None, 1, 20),
    ]


def test_opposite_quote_is_ordinary_string_content() -> None:
    assert Lexer('"it\'s healthy"').tokenize() == [
        Token(TokenType.STRING, "it's healthy", 1, 1),
        Token(TokenType.EOF, None, 1, 15),
    ]
    assert Lexer("'status = \"healthy\"'").tokenize() == [
        Token(TokenType.STRING, 'status = "healthy"', 1, 1),
        Token(TokenType.EOF, None, 1, 21),
    ]


def test_comment_marker_inside_double_quoted_string_is_text() -> None:
    assert Lexer('"-- not a comment"').tokenize() == [
        Token(TokenType.STRING, "-- not a comment", 1, 1),
        Token(TokenType.EOF, None, 1, 19),
    ]


def test_real_comment_after_double_quoted_string_preserves_newline() -> None:
    assert Lexer('"hello" -- comment\n').tokenize() == [
        Token(TokenType.STRING, "hello", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 19),
        Token(TokenType.EOF, None, 2, 1),
    ]


@pytest.mark.parametrize(
    "value",
    ["443", "3.14", "500ms", "92.5%", "#timeout", "func", "true", "1..1000"],
)
def test_literal_looking_contents_remain_strings(value: str) -> None:
    source = f'"{value}"'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, value, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_double_quoted_strings_across_lf_preserve_positions() -> None:
    assert Lexer('"one"\n"two"').tokenize() == [
        Token(TokenType.STRING, "one", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 6),
        Token(TokenType.STRING, "two", 2, 1),
        Token(TokenType.EOF, None, 2, 6),
    ]


def test_double_quoted_strings_across_crlf_emit_one_newline() -> None:
    assert Lexer('"one"\r\n"two"').tokenize() == [
        Token(TokenType.STRING, "one", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 6),
        Token(TokenType.STRING, "two", 2, 1),
        Token(TokenType.EOF, None, 2, 6),
    ]


def test_double_quoted_string_after_newline_preserves_position() -> None:
    assert Lexer('\n  "hello"').tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 1),
        Token(TokenType.INDENT, None, 2, 1),
        Token(TokenType.STRING, "hello", 2, 3),
        Token(TokenType.DEDENT, None, 2, 10),
        Token(TokenType.EOF, None, 2, 10),
    ]


@pytest.mark.parametrize("source", ['"hello', '"hello\n', '"hello\r\n'])
def test_unterminated_double_quoted_string_uses_existing_diagnostic(
    source: str,
) -> None:
    with pytest.raises(UnterminatedStringError) as error:
        Lexer(source).tokenize()

    assert isinstance(error.value, LexerError)
    assert error.value.character == '"'
    assert error.value.line == 1
    assert error.value.column == 1
    assert str(error.value) == (
        "Unterminated double-quoted string at line 1, column 1"
    )


def test_same_double_quote_delimiter_terminates_string() -> None:
    assert Lexer('"hello"world').tokenize() == [
        Token(TokenType.STRING, "hello", 1, 1),
        Token(TokenType.IDENT, "world", 1, 8),
        Token(TokenType.EOF, None, 1, 13),
    ]


@pytest.mark.parametrize(
    ("source", "value"),
    [("'hello'", "hello"), ("'-- text'", "-- text"), ("'500ms'", "500ms"), ("''", "")],
)
def test_existing_single_quoted_strings_remain_unchanged(
    source: str, value: str
) -> None:
    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, value, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_f_prefix_remains_an_identifier() -> None:
    assert Lexer('f"hello"').tokenize() == [
        Token(TokenType.IDENT, "f", 1, 1),
        Token(TokenType.STRING, "hello", 1, 2),
        Token(TokenType.EOF, None, 1, 9),
    ]
