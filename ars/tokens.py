"""Token model shared by the ARS lexer and later compiler stages."""

from dataclasses import dataclass
from enum import Enum, auto
from types import MappingProxyType
from typing import Final, Mapping


class TokenType(Enum):
    """Kinds of tokens in the initial ARS 0.0.1 lexical grammar."""

    IDENT = auto()
    CONSTANT_IDENT = auto()

    NUMBER = auto()
    STRING = auto()
    DURATION = auto()
    PERCENTAGE = auto()

    TRUE = auto()
    FALSE = auto()
    NULL = auto()

    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()

    COLON = auto()
    COMMA = auto()
    DOT = auto()

    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()

    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    MOD = auto()

    EQ = auto()
    NE = auto()
    LT = auto()
    LTE = auto()
    GT = auto()
    GTE = auto()

    RANGE = auto()
    NULL_COALESCE = auto()

    FUNC = auto()
    RETURN = auto()
    WHEN = auto()

    IF = auto()
    ELIF = auto()
    ELSE = auto()

    FOR = auto()
    IN = auto()
    BY = auto()
    LOOP = auto()
    BREAK = auto()
    CONTINUE = auto()
    COLLECT = auto()

    EXCEPT = auto()

    AND = auto()
    OR = auto()
    NOT = auto()
    IS = auto()


@dataclass(frozen=True, slots=True)
class Token:
    """A lexical token and the source position at which it starts."""

    type: TokenType
    value: object
    line: int
    column: int


KEYWORDS: Final[Mapping[str, TokenType]] = MappingProxyType(
    {
        "true": TokenType.TRUE,
        "false": TokenType.FALSE,
        "null": TokenType.NULL,
        "func": TokenType.FUNC,
        "return": TokenType.RETURN,
        "when": TokenType.WHEN,
        "if": TokenType.IF,
        "elif": TokenType.ELIF,
        "else": TokenType.ELSE,
        "for": TokenType.FOR,
        "in": TokenType.IN,
        "by": TokenType.BY,
        "loop": TokenType.LOOP,
        "break": TokenType.BREAK,
        "continue": TokenType.CONTINUE,
        "collect": TokenType.COLLECT,
        "except": TokenType.EXCEPT,
        "and": TokenType.AND,
        "or": TokenType.OR,
        "not": TokenType.NOT,
        "is": TokenType.IS,
    }
)


def keyword_type(identifier: str) -> TokenType | None:
    """Return the dedicated type for an ARS keyword, if one exists."""

    return KEYWORDS.get(identifier)
