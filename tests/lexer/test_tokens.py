import pytest

from ars.tokens import KEYWORDS, Token, TokenType, keyword_type


REQUIRED_TOKEN_TYPES = {
    "IDENT",
    "CONSTANT_IDENT",
    "NUMBER",
    "STRING",
    "DURATION",
    "PERCENTAGE",
    "TRUE",
    "FALSE",
    "NULL",
    "NEWLINE",
    "INDENT",
    "DEDENT",
    "EOF",
    "COLON",
    "COMMA",
    "DOT",
    "LPAREN",
    "RPAREN",
    "LBRACKET",
    "RBRACKET",
    "LBRACE",
    "RBRACE",
    "PLUS",
    "MINUS",
    "STAR",
    "SLASH",
    "MOD",
    "EQ",
    "NE",
    "LT",
    "LTE",
    "GT",
    "GTE",
    "RANGE",
    "NULL_COALESCE",
}


@pytest.mark.parametrize(
    ("token_type", "value"),
    [
        (TokenType.IDENT, "timeout"),
        (TokenType.CONSTANT_IDENT, "default_timeout"),
        (TokenType.NUMBER, 443),
        (TokenType.STRING, "node1.example.com"),
        (TokenType.DURATION, "500ms"),
        (TokenType.PERCENTAGE, "75%"),
        (TokenType.TRUE, True),
        (TokenType.FALSE, False),
        (TokenType.NULL, None),
    ],
)
def test_token_can_represent_values(token_type: TokenType, value: object) -> None:
    token = Token(token_type, value, line=1, column=1)

    assert token.type is token_type
    assert token.value == value


def test_token_retains_source_position() -> None:
    token = Token(TokenType.RANGE, "..", line=12, column=8)

    assert token.line == 12
    assert token.column == 8


def test_required_token_types_are_distinguishable() -> None:
    required_types = {TokenType[name] for name in REQUIRED_TOKEN_TYPES}

    assert len(required_types) == len(REQUIRED_TOKEN_TYPES)
    assert TokenType.IDENT is not TokenType.CONSTANT_IDENT
    assert TokenType.DOT is not TokenType.RANGE


@pytest.mark.parametrize(("keyword", "expected_type"), KEYWORDS.items())
def test_keyword_lookup_uses_dedicated_token_types(
    keyword: str, expected_type: TokenType
) -> None:
    assert keyword_type(keyword) is expected_type


@pytest.mark.parametrize("identifier", ["server", "sync", "warn", "Func", "TRUE"])
def test_keyword_lookup_leaves_identifiers_unchanged(identifier: str) -> None:
    assert keyword_type(identifier) is None
