import pytest

from ars.lexer import Lexer
from ars.tokens import Token, TokenType


def test_every_punctuation_character_preserves_value_and_position() -> None:
    assert Lexer(":,.()[]{}").tokenize() == [
        Token(TokenType.COLON, ":", 1, 1),
        Token(TokenType.COMMA, ",", 1, 2),
        Token(TokenType.DOT, ".", 1, 3),
        Token(TokenType.LPAREN, "(", 1, 4),
        Token(TokenType.RPAREN, ")", 1, 5),
        Token(TokenType.LBRACKET, "[", 1, 6),
        Token(TokenType.RBRACKET, "]", 1, 7),
        Token(TokenType.LBRACE, "{", 1, 8),
        Token(TokenType.RBRACE, "}", 1, 9),
        Token(TokenType.EOF, None, 1, 10),
    ]


def test_assignment_shaped_source_is_only_tokenized() -> None:
    assert Lexer("host: 'node1'").tokenize() == [
        Token(TokenType.IDENT, "host", 1, 1),
        Token(TokenType.COLON, ":", 1, 5),
        Token(TokenType.STRING, "node1", 1, 7),
        Token(TokenType.EOF, None, 1, 14),
    ]


def test_constant_declaration_shaped_source_is_only_tokenized() -> None:
    assert Lexer("#timeout: 3").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 1),
        Token(TokenType.COLON, ":", 1, 9),
        Token(TokenType.NUMBER, 3, 1, 11),
        Token(TokenType.EOF, None, 1, 12),
    ]


def test_function_call_shaped_source_is_only_tokenized() -> None:
    assert Lexer("print('hello')").tokenize() == [
        Token(TokenType.IDENT, "print", 1, 1),
        Token(TokenType.LPAREN, "(", 1, 6),
        Token(TokenType.STRING, "hello", 1, 7),
        Token(TokenType.RPAREN, ")", 1, 14),
        Token(TokenType.EOF, None, 1, 15),
    ]


def test_list_shaped_source_is_only_tokenized() -> None:
    assert Lexer("ports: [22, 80, 443]").tokenize() == [
        Token(TokenType.IDENT, "ports", 1, 1),
        Token(TokenType.COLON, ":", 1, 6),
        Token(TokenType.LBRACKET, "[", 1, 8),
        Token(TokenType.NUMBER, 22, 1, 9),
        Token(TokenType.COMMA, ",", 1, 11),
        Token(TokenType.NUMBER, 80, 1, 13),
        Token(TokenType.COMMA, ",", 1, 15),
        Token(TokenType.NUMBER, 443, 1, 17),
        Token(TokenType.RBRACKET, "]", 1, 20),
        Token(TokenType.EOF, None, 1, 21),
    ]


def test_brace_shaped_source_is_only_tokenized() -> None:
    assert Lexer("config: {'host', 'api'}").tokenize() == [
        Token(TokenType.IDENT, "config", 1, 1),
        Token(TokenType.COLON, ":", 1, 7),
        Token(TokenType.LBRACE, "{", 1, 9),
        Token(TokenType.STRING, "host", 1, 10),
        Token(TokenType.COMMA, ",", 1, 16),
        Token(TokenType.STRING, "api", 1, 18),
        Token(TokenType.RBRACE, "}", 1, 23),
        Token(TokenType.EOF, None, 1, 24),
    ]


def test_member_access_shaped_source_is_only_tokenized() -> None:
    assert Lexer("response.data").tokenize() == [
        Token(TokenType.IDENT, "response", 1, 1),
        Token(TokenType.DOT, ".", 1, 9),
        Token(TokenType.IDENT, "data", 1, 10),
        Token(TokenType.EOF, None, 1, 14),
    ]


def test_decimal_point_remains_part_of_number() -> None:
    tokens = Lexer("3.14").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 3.14, 1, 1),
        Token(TokenType.EOF, None, 1, 5),
    ]
    assert type(tokens[0].value) is float


def test_range_uses_longest_match_before_dot() -> None:
    tokens = Lexer("1..1000").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 1, 1, 1),
        Token(TokenType.RANGE, "..", 1, 2),
        Token(TokenType.NUMBER, 1000, 1, 4),
        Token(TokenType.EOF, None, 1, 8),
    ]
    assert type(tokens[0].value) is int


@pytest.mark.parametrize(
    "value",
    ["api.example.com:443/path", "a,b,c", "[a, b, {c}]", "(test)"],
)
def test_punctuation_inside_single_quoted_string_remains_content(
    value: str,
) -> None:
    source = f"'{value}'"

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, value, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_punctuation_inside_double_quoted_string_remains_content() -> None:
    source = '"[a, b, {c}]: response.data"'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, "[a, b, {c}]: response.data", 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_comment_after_punctuation_shaped_source_is_ignored() -> None:
    assert Lexer("host: 'api' -- comment\n").tokenize() == [
        Token(TokenType.IDENT, "host", 1, 1),
        Token(TokenType.COLON, ":", 1, 5),
        Token(TokenType.STRING, "api", 1, 7),
        Token(TokenType.NEWLINE, "\n", 1, 23),
        Token(TokenType.EOF, None, 2, 1),
    ]


@pytest.mark.parametrize(
    ("source", "token"),
    [
        ("(", Token(TokenType.LPAREN, "(", 1, 1)),
        ("]", Token(TokenType.RBRACKET, "]", 1, 1)),
        ("}", Token(TokenType.RBRACE, "}", 1, 1)),
    ],
)
def test_unbalanced_delimiter_is_lexically_valid(
    source: str, token: Token
) -> None:
    assert Lexer(source).tokenize() == [
        token,
        Token(TokenType.EOF, None, 1, 2),
    ]


def test_repeated_punctuation_has_no_contextual_restrictions() -> None:
    assert [token.type for token in Lexer("::,,,(((]]]").tokenize()] == [
        TokenType.COLON,
        TokenType.COLON,
        TokenType.COMMA,
        TokenType.COMMA,
        TokenType.COMMA,
        TokenType.LPAREN,
        TokenType.LPAREN,
        TokenType.LPAREN,
        TokenType.RBRACKET,
        TokenType.RBRACKET,
        TokenType.RBRACKET,
        TokenType.EOF,
    ]


def test_punctuation_and_numbers_preserve_exact_positions() -> None:
    assert Lexer("  [1, 2]").tokenize() == [
        Token(TokenType.INDENT, None, 1, 1),
        Token(TokenType.LBRACKET, "[", 1, 3),
        Token(TokenType.NUMBER, 1, 1, 4),
        Token(TokenType.COMMA, ",", 1, 5),
        Token(TokenType.NUMBER, 2, 1, 7),
        Token(TokenType.RBRACKET, "]", 1, 8),
        Token(TokenType.DEDENT, None, 1, 9),
        Token(TokenType.EOF, None, 1, 9),
    ]


def test_crlf_preserves_punctuation_position_on_next_line() -> None:
    assert Lexer(":\r\n  [").tokenize() == [
        Token(TokenType.COLON, ":", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 2),
        Token(TokenType.INDENT, None, 2, 1),
        Token(TokenType.LBRACKET, "[", 2, 3),
        Token(TokenType.DEDENT, None, 2, 4),
        Token(TokenType.EOF, None, 2, 4),
    ]
