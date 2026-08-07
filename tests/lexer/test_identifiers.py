import pytest

from ars.lexer import Lexer, LexerError
from ars.tokens import KEYWORDS, Token, TokenType


def test_basic_identifier() -> None:
    assert Lexer("server").tokenize() == [
        Token(TokenType.IDENT, "server", 1, 1),
        Token(TokenType.EOF, None, 1, 7),
    ]


@pytest.mark.parametrize(
    "identifier",
    ["node123", "_private", "db_primary", "node_1", "_", "HTTP2", "a1b2"],
)
def test_identifier_forms(identifier: str) -> None:
    assert Lexer(identifier).tokenize() == [
        Token(TokenType.IDENT, identifier, 1, 1),
        Token(TokenType.EOF, None, 1, len(identifier) + 1),
    ]


def test_multiple_identifiers_preserve_positions() -> None:
    assert Lexer("server timeout host").tokenize() == [
        Token(TokenType.IDENT, "server", 1, 1),
        Token(TokenType.IDENT, "timeout", 1, 8),
        Token(TokenType.IDENT, "host", 1, 16),
        Token(TokenType.EOF, None, 1, 20),
    ]


def test_identifiers_and_newline_preserve_positions() -> None:
    assert Lexer("server\n  timeout").tokenize() == [
        Token(TokenType.IDENT, "server", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 7),
        Token(TokenType.IDENT, "timeout", 2, 3),
        Token(TokenType.EOF, None, 2, 10),
    ]


def test_every_existing_keyword_uses_its_dedicated_token_type() -> None:
    source = " ".join(KEYWORDS)
    tokens = Lexer(source).tokenize()

    assert [token.type for token in tokens] == [*KEYWORDS.values(), TokenType.EOF]

    column = 1
    for text, token_type, token in zip(KEYWORDS, KEYWORDS.values(), tokens):
        if token_type is TokenType.TRUE:
            expected_value: object = True
        elif token_type is TokenType.FALSE:
            expected_value = False
        elif token_type is TokenType.NULL:
            expected_value = None
        else:
            expected_value = text

        assert token.value == expected_value
        assert (token.line, token.column) == (1, column)
        column += len(text) + 1


def test_boolean_literals_have_semantic_values() -> None:
    assert Lexer("true false").tokenize() == [
        Token(TokenType.TRUE, True, 1, 1),
        Token(TokenType.FALSE, False, 1, 6),
        Token(TokenType.EOF, None, 1, 11),
    ]


def test_null_literal_has_semantic_value() -> None:
    assert Lexer("null").tokenize() == [
        Token(TokenType.NULL, None, 1, 1),
        Token(TokenType.EOF, None, 1, 5),
    ]


def test_keywords_are_case_sensitive() -> None:
    assert Lexer("func Func FUNC true True TRUE").tokenize() == [
        Token(TokenType.FUNC, "func", 1, 1),
        Token(TokenType.IDENT, "Func", 1, 6),
        Token(TokenType.IDENT, "FUNC", 1, 11),
        Token(TokenType.TRUE, True, 1, 16),
        Token(TokenType.IDENT, "True", 1, 21),
        Token(TokenType.IDENT, "TRUE", 1, 26),
        Token(TokenType.EOF, None, 1, 30),
    ]


def test_keyword_prefixes_are_single_identifiers() -> None:
    assert Lexer("ifelse return_value formatter").tokenize() == [
        Token(TokenType.IDENT, "ifelse", 1, 1),
        Token(TokenType.IDENT, "return_value", 1, 8),
        Token(TokenType.IDENT, "formatter", 1, 21),
        Token(TokenType.EOF, None, 1, 30),
    ]


def test_future_resource_words_remain_identifiers() -> None:
    source = "service disk systemd audit parallel http tcp log"
    tokens = Lexer(source).tokenize()

    assert [token.type for token in tokens] == [TokenType.IDENT] * 8 + [
        TokenType.EOF
    ]
    assert [token.value for token in tokens[:-1]] == source.split()


def test_comment_after_identifier_preserves_newline() -> None:
    assert Lexer("server -- comment\n").tokenize() == [
        Token(TokenType.IDENT, "server", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 18),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_comment_without_separating_whitespace() -> None:
    assert Lexer("server--comment").tokenize() == [
        Token(TokenType.IDENT, "server", 1, 1),
        Token(TokenType.EOF, None, 1, 16),
    ]


@pytest.mark.parametrize("source", ["123", "1server"])
def test_numeric_start_remains_unsupported(source: str) -> None:
    with pytest.raises(LexerError) as error:
        Lexer(source).tokenize()

    assert error.value.character == "1"
    assert error.value.line == 1
    assert error.value.column == 1


def test_non_ascii_letter_is_not_an_identifier() -> None:
    with pytest.raises(LexerError) as error:
        Lexer("сервер").tokenize()

    assert error.value.character == "с"
    assert error.value.line == 1
    assert error.value.column == 1
