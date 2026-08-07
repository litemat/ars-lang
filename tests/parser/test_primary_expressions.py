import pytest

from ars.ast import (
    BooleanLiteral,
    DurationLiteral,
    Expression,
    Identifier,
    Literal,
    Node,
    NullLiteral,
    NumberLiteral,
    PercentageLiteral,
    StringLiteral,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import Token, TokenType


EOF = Token(TokenType.EOF, None, 7, 30)


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        (
            Token(TokenType.IDENT, "server", 7, 13),
            Identifier(line=7, column=13, name="server"),
        ),
        (
            Token(TokenType.IDENT, "Server", 7, 13),
            Identifier(line=7, column=13, name="Server"),
        ),
        (
            Token(TokenType.IDENT, "SERVER", 7, 13),
            Identifier(line=7, column=13, name="SERVER"),
        ),
        (
            Token(TokenType.NUMBER, 10, 7, 13),
            NumberLiteral(line=7, column=13, value=10),
        ),
        (
            Token(TokenType.NUMBER, 3.14, 7, 13),
            NumberLiteral(line=7, column=13, value=3.14),
        ),
        (
            Token(TokenType.STRING, "hello", 7, 13),
            StringLiteral(line=7, column=13, value="hello"),
        ),
        (
            Token(TokenType.STRING, "hello\nworld", 7, 13),
            StringLiteral(line=7, column=13, value="hello\nworld"),
        ),
        (
            Token(TokenType.TRUE, True, 7, 13),
            BooleanLiteral(line=7, column=13, value=True),
        ),
        (
            Token(TokenType.FALSE, False, 7, 13),
            BooleanLiteral(line=7, column=13, value=False),
        ),
        (
            Token(TokenType.NULL, None, 7, 13),
            NullLiteral(line=7, column=13),
        ),
        (
            Token(TokenType.DURATION, "3s", 7, 13),
            DurationLiteral(line=7, column=13, value="3s"),
        ),
        (
            Token(TokenType.DURATION, "500ms", 7, 13),
            DurationLiteral(line=7, column=13, value="500ms"),
        ),
        (
            Token(TokenType.DURATION, "0.5s", 7, 13),
            DurationLiteral(line=7, column=13, value="0.5s"),
        ),
        (
            Token(TokenType.PERCENTAGE, "80%", 7, 13),
            PercentageLiteral(line=7, column=13, value="80%"),
        ),
        (
            Token(TokenType.PERCENTAGE, "92.5%", 7, 13),
            PercentageLiteral(line=7, column=13, value="92.5%"),
        ),
    ],
)
def test_supported_token_maps_to_ast_and_consumes_exactly_one(
    token: Token, expected: Expression
) -> None:
    parser = Parser([token, EOF])

    expression = parser.parse_primary()

    assert expression == expected
    assert isinstance(expression, Expression)
    assert isinstance(expression, Node)
    assert parser.current() is EOF
    if isinstance(expression, Literal):
        assert type(expression.value) is type(token.value)


def test_primary_consumption_stops_at_newline() -> None:
    identifier = Token(TokenType.IDENT, "server", 1, 1)
    newline = Token(TokenType.NEWLINE, "\n", 1, 7)
    parser = Parser([identifier, newline, EOF])

    assert parser.parse_primary() == Identifier(
        line=1,
        column=1,
        name="server",
    )
    assert parser.current() is newline


@pytest.mark.parametrize(
    ("token_type", "value"),
    [
        (TokenType.PLUS, "+"),
        (TokenType.MINUS, "-"),
        (TokenType.LPAREN, "("),
        (TokenType.LBRACKET, "["),
        (TokenType.NEWLINE, "\n"),
        (TokenType.INDENT, None),
        (TokenType.DEDENT, None),
        (TokenType.CONSTANT_IDENT, "timeout"),
        (TokenType.IF, "if"),
        (TokenType.FUNC, "func"),
        (TokenType.RETURN, "return"),
        (TokenType.BY, "by"),
        (TokenType.IN, "in"),
        (TokenType.WHEN, "when"),
        (TokenType.EXCEPT, "except"),
        (TokenType.AND, "and"),
        (TokenType.OR, "or"),
        (TokenType.NOT, "not"),
        (TokenType.IS, "is"),
        (TokenType.EOF, None),
    ],
)
def test_unsupported_primary_raises_without_consuming(
    token_type: TokenType, value: object
) -> None:
    token = Token(token_type, value, 4, 9)
    tokens = [token] if token_type is TokenType.EOF else [token, EOF]
    parser = Parser(tokens)

    with pytest.raises(ParserError) as error:
        parser.parse_primary()

    assert error.value.token is token
    assert error.value.expected == "expression"
    assert error.value.actual is token_type
    assert (error.value.line, error.value.column) == (4, 9)
    assert str(error.value) == (
        f"Expected expression, found {token_type.name} at line 4, column 9"
    )
    assert parser.current() is token


@pytest.mark.parametrize(
    ("tokens", "expected", "remaining_type"),
    [
        (
            [
                Token(TokenType.NUMBER, 1, 1, 1),
                Token(TokenType.PLUS, "+", 1, 3),
                Token(TokenType.NUMBER, 2, 1, 5),
                EOF,
            ],
            NumberLiteral(line=1, column=1, value=1),
            TokenType.PLUS,
        ),
        (
            [
                Token(TokenType.NUMBER, 1, 1, 1),
                Token(TokenType.RANGE, "..", 1, 2),
                Token(TokenType.NUMBER, 10, 1, 4),
                EOF,
            ],
            NumberLiteral(line=1, column=1, value=1),
            TokenType.RANGE,
        ),
        (
            [
                Token(TokenType.IDENT, "response", 1, 1),
                Token(TokenType.DOT, ".", 1, 9),
                Token(TokenType.IDENT, "data", 1, 10),
                EOF,
            ],
            Identifier(line=1, column=1, name="response"),
            TokenType.DOT,
        ),
        (
            [
                Token(TokenType.IDENT, "print", 1, 1),
                Token(TokenType.LPAREN, "(", 1, 6),
                Token(TokenType.STRING, "hello", 1, 7),
                Token(TokenType.RPAREN, ")", 1, 14),
                EOF,
            ],
            Identifier(line=1, column=1, name="print"),
            TokenType.LPAREN,
        ),
    ],
)
def test_primary_does_not_consume_future_expression_syntax(
    tokens: list[Token], expected: Expression, remaining_type: TokenType
) -> None:
    parser = Parser(tokens)

    assert parser.parse_primary() == expected
    assert parser.current().type is remaining_type


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("server", Identifier(line=1, column=1, name="server")),
        ("443", NumberLiteral(line=1, column=1, value=443)),
        ("3.14", NumberLiteral(line=1, column=1, value=3.14)),
        (
            r'"hello\nworld"',
            StringLiteral(line=1, column=1, value="hello\nworld"),
        ),
        ("true", BooleanLiteral(line=1, column=1, value=True)),
        ("false", BooleanLiteral(line=1, column=1, value=False)),
        ("null", NullLiteral(line=1, column=1)),
        ("3s", DurationLiteral(line=1, column=1, value="3s")),
        ("500ms", DurationLiteral(line=1, column=1, value="500ms")),
        ("92.5%", PercentageLiteral(line=1, column=1, value="92.5%")),
    ],
)
def test_source_lexer_parser_primary_ast_integration(
    source: str, expected: Expression
) -> None:
    parser = Parser(Lexer(source).tokenize())

    assert parser.parse_primary() == expected
    assert parser.is_at_end() is True
