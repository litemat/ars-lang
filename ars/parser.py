"""Token cursor infrastructure for the future ARS parser."""

from collections.abc import Sequence

from ars.tokens import Token, TokenType


class ParserError(Exception):
    """A required parser token was not present at the current position."""

    def __init__(
        self,
        token: Token,
        expected: TokenType,
        message: str | None = None,
    ) -> None:
        self.token = token
        self.expected = expected
        self.actual = token.type
        self.line = token.line
        self.column = token.column
        self.message = message or (
            f"Expected {expected.name}, found {token.type.name}"
        )
        super().__init__(
            f"{self.message} at line {self.line}, column {self.column}"
        )


class Parser:
    """Own and navigate an immutable snapshot of an ARS token stream."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        self._tokens = tuple(tokens)
        if not self._tokens:
            raise ValueError("Parser requires at least one token")
        self._index = 0

    def current(self) -> Token:
        """Return the current token without consuming it."""

        return self._tokens[self._index]

    def peek(self, offset: int = 1) -> Token:
        """Return a token at a non-negative offset, bounded by final EOF."""

        if offset < 0:
            raise ValueError("Parser lookahead offset cannot be negative")

        index = self._index + offset
        if index >= len(self._tokens):
            return self._tokens[-1]
        return self._tokens[index]

    def advance(self) -> Token:
        """Return the current token and move at most as far as EOF."""

        token = self.current()
        if not self.is_at_end():
            self._index += 1
        return token

    def check(self, token_type: TokenType) -> bool:
        """Return whether the current token has the requested type."""

        return self.current().type is token_type

    def match(self, *token_types: TokenType) -> bool:
        """Consume one current token if its type is among token_types."""

        if self.current().type not in token_types:
            return False
        self.advance()
        return True

    def expect(
        self,
        token_type: TokenType,
        message: str | None = None,
    ) -> Token:
        """Consume token_type or raise a positioned ParserError."""

        if not self.check(token_type):
            raise ParserError(self.current(), token_type, message)
        return self.advance()

    def is_at_end(self) -> bool:
        """Return whether the current token is the final EOF marker."""

        return self.current().type is TokenType.EOF
