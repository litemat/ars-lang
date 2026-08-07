import pytest

from ars.lexer import Lexer, LexerError, UnterminatedStringError
from ars.tokens import Token, TokenType


def test_basic_string_excludes_quotes_from_value() -> None:
    assert Lexer("'hello'").tokenize() == [
        Token(TokenType.STRING, "hello", 1, 1),
        Token(TokenType.EOF, None, 1, 8),
    ]


def test_empty_string() -> None:
    assert Lexer("''").tokenize() == [
        Token(TokenType.STRING, "", 1, 1),
        Token(TokenType.EOF, None, 1, 3),
    ]


@pytest.mark.parametrize(
    "value",
    [
        "hello world",
        "api.example.com",
        "/var/log/nginx/access.log",
        "status = healthy",
        "123",
        "500ms",
        "80%",
        "func return if",
        "-- this is text",
        "#timeout",
    ],
)
def test_supported_contents_are_preserved_without_recursive_scanning(
    value: str,
) -> None:
    source = f"'{value}'"

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, value, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_internal_whitespace_is_not_trimmed() -> None:
    assert Lexer("'  hello   world  '").tokenize() == [
        Token(TokenType.STRING, "  hello   world  ", 1, 1),
        Token(TokenType.EOF, None, 1, 20),
    ]


def test_string_after_leading_whitespace_preserves_position() -> None:
    assert Lexer("   'hello'").tokenize() == [
        Token(TokenType.STRING, "hello", 1, 4),
        Token(TokenType.EOF, None, 1, 11),
    ]


def test_multiple_strings_are_separate_tokens() -> None:
    assert Lexer("'one' 'two' 'three'").tokenize() == [
        Token(TokenType.STRING, "one", 1, 1),
        Token(TokenType.STRING, "two", 1, 7),
        Token(TokenType.STRING, "three", 1, 13),
        Token(TokenType.EOF, None, 1, 20),
    ]


def test_strings_across_lf_preserve_positions() -> None:
    assert Lexer("'one'\n'two'").tokenize() == [
        Token(TokenType.STRING, "one", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 6),
        Token(TokenType.STRING, "two", 2, 1),
        Token(TokenType.EOF, None, 2, 6),
    ]


def test_strings_across_crlf_emit_one_newline() -> None:
    assert Lexer("'one'\r\n'two'").tokenize() == [
        Token(TokenType.STRING, "one", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 6),
        Token(TokenType.STRING, "two", 2, 1),
        Token(TokenType.EOF, None, 2, 6),
    ]


def test_comment_marker_inside_string_is_text() -> None:
    assert Lexer("'-- not a comment'").tokenize() == [
        Token(TokenType.STRING, "-- not a comment", 1, 1),
        Token(TokenType.EOF, None, 1, 19),
    ]


def test_real_comment_after_string_preserves_newline() -> None:
    assert Lexer("'hello' -- comment\n").tokenize() == [
        Token(TokenType.STRING, "hello", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 19),
        Token(TokenType.EOF, None, 2, 1),
    ]


@pytest.mark.parametrize("value", ["func", "true", "null", "443", "3.14", "500ms", "92.5%"])
def test_keyword_and_literal_looking_contents_remain_strings(value: str) -> None:
    tokens = Lexer(f"'{value}'").tokenize()

    assert tokens[0] == Token(TokenType.STRING, value, 1, 1)
    assert tokens[1].type is TokenType.EOF


@pytest.mark.parametrize("source", ["'hello", "'hello\n", "'hello\r\n"])
def test_unterminated_string_reports_opening_position(source: str) -> None:
    with pytest.raises(UnterminatedStringError) as error:
        Lexer(source).tokenize()

    assert isinstance(error.value, LexerError)
    assert error.value.character == "'"
    assert error.value.line == 1
    assert error.value.column == 1
    assert str(error.value) == (
        "Unterminated single-quoted string at line 1, column 1"
    )


def test_unescaped_quote_terminates_string() -> None:
    assert Lexer("'abc'def").tokenize() == [
        Token(TokenType.STRING, "abc", 1, 1),
        Token(TokenType.IDENT, "def", 1, 6),
        Token(TokenType.EOF, None, 1, 9),
    ]


def test_double_quoted_string_remains_unsupported() -> None:
    with pytest.raises(LexerError) as error:
        Lexer('"hello"').tokenize()

    assert error.value.character == '"'
    assert error.value.line == 1
    assert error.value.column == 1


def test_existing_literals_outside_strings_are_unchanged() -> None:
    tokens = Lexer("500ms 92.5% 443 true #timeout").tokenize()

    assert [token.type for token in tokens] == [
        TokenType.DURATION,
        TokenType.PERCENTAGE,
        TokenType.NUMBER,
        TokenType.TRUE,
        TokenType.CONSTANT_IDENT,
        TokenType.EOF,
    ]
