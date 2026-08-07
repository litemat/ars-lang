"""Initial source traversal for the ARS lexer."""

from ars.tokens import Token, TokenType, keyword_type


_DURATION_SUFFIXES = ("ms", "s", "m", "h")
_STRING_ESCAPES = {
    "\\": "\\",
    "'": "'",
    '"': '"',
    "n": "\n",
    "r": "\r",
    "t": "\t",
}
_MULTI_CHARACTER_TOKEN_TYPES = {
    "!=": TokenType.NE,
    "<=": TokenType.LTE,
    ">=": TokenType.GTE,
    "..": TokenType.RANGE,
    "??": TokenType.NULL_COALESCE,
}
_SINGLE_CHARACTER_TOKEN_TYPES = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.MOD,
    "=": TokenType.EQ,
    "<": TokenType.LT,
    ">": TokenType.GT,
    ":": TokenType.COLON,
    ",": TokenType.COMMA,
    ".": TokenType.DOT,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
}
_GROUP_OPENERS = "([{"
_GROUP_CLOSERS = ")]}"


class LexerError(Exception):
    """Temporary error for input unsupported by the current lexer milestone."""

    def __init__(self, character: str, line: int, column: int) -> None:
        self.character = character
        self.line = line
        self.column = column
        super().__init__(
            f"Unsupported character {character!r} at line {line}, column {column}"
        )


class UnterminatedStringError(LexerError):
    """An opening string quote was not closed on its physical source line."""

    def __init__(self, line: int, column: int, delimiter: str = "'") -> None:
        self.character = delimiter
        self.line = line
        self.column = column
        quote_name = "single-quoted" if delimiter == "'" else "double-quoted"
        Exception.__init__(
            self,
            f"Unterminated {quote_name} string at line {line}, column {column}",
        )


class InvalidEscapeSequenceError(LexerError):
    """A string contains an escape sequence unsupported by ARS."""

    def __init__(self, escaped: str, line: int, column: int) -> None:
        self.character = "\\"
        self.escape_sequence = f"\\{escaped}"
        self.line = line
        self.column = column
        Exception.__init__(
            self,
            f"Invalid escape sequence {self.escape_sequence} "
            f"at line {line}, column {column}",
        )


class IndentationLexerError(LexerError):
    """A significant line has invalid leading indentation."""

    def __init__(
        self,
        message: str,
        line: int,
        column: int,
        *,
        actual_width: int | None = None,
        expected_levels: tuple[int, ...] = (),
        character: str | None = None,
    ) -> None:
        self.character = character
        self.line = line
        self.column = column
        self.actual_width = actual_width
        self.expected_levels = expected_levels
        Exception.__init__(self, message)


class Lexer:
    """Traverse ARS source and emit the token kinds implemented so far."""

    def __init__(self, source: str) -> None:
        self._source = source
        self._index = 0
        self._line = 1
        self._column = 1
        self._indent_stack = [0]
        self._at_line_start = True
        self._group_depth = 0

    def tokenize(self) -> list[Token]:
        """Tokenize operators, punctuation, literals, comments, and lines."""

        tokens: list[Token] = []

        while not self._at_end():
            if self._at_line_start:
                tokens.extend(self._consume_indentation())
                if self._at_end():
                    break

            character = self._peek()

            if character in (" ", "\t"):
                self._advance()
            elif character == "-" and self._peek(1) == "-":
                self._consume_comment()
            elif character == "\n" or (
                character == "\r" and self._peek(1) == "\n"
            ):
                tokens.append(self._consume_newline())
            elif character == "#":
                tokens.append(self._consume_constant_identifier())
            elif character in ("'", '"'):
                tokens.append(self._consume_string(character))
            elif self._is_identifier_start(character):
                tokens.append(self._consume_identifier())
            elif self._is_decimal_digit(character):
                tokens.append(self._consume_number())
            elif (
                two_characters := self._source[self._index : self._index + 2]
            ) in _MULTI_CHARACTER_TOKEN_TYPES:
                tokens.append(
                    self._consume_symbol(
                        _MULTI_CHARACTER_TOKEN_TYPES[two_characters],
                        two_characters,
                    )
                )
            elif character in _SINGLE_CHARACTER_TOKEN_TYPES:
                tokens.append(
                    self._consume_symbol(
                        _SINGLE_CHARACTER_TOKEN_TYPES[character], character
                    )
                )
            else:
                raise LexerError(character, self._line, self._column)

        while len(self._indent_stack) > 1:
            self._indent_stack.pop()
            tokens.append(
                Token(TokenType.DEDENT, None, self._line, self._column)
            )
        tokens.append(Token(TokenType.EOF, None, self._line, self._column))
        return tokens

    def _at_end(self) -> bool:
        return self._index >= len(self._source)

    def _peek(self, offset: int = 0) -> str | None:
        index = self._index + offset
        if index >= len(self._source):
            return None
        return self._source[index]

    def _advance(self) -> str:
        character = self._source[self._index]
        self._index += 1

        if character == "\n":
            self._line += 1
            self._column = 1
        else:
            self._column += 1

        return character

    def _consume_newline(self) -> Token:
        line = self._line
        column = self._column

        if self._peek() == "\r":
            self._advance()
        self._advance()
        self._at_line_start = True

        return Token(TokenType.NEWLINE, "\n", line, column)

    def _consume_indentation(self) -> list[Token]:
        self._at_line_start = False

        if self._group_depth > 0:
            return []

        offset = 0
        first_tab_offset: int | None = None
        while self._peek(offset) in (" ", "\t"):
            if self._peek(offset) == "\t" and first_tab_offset is None:
                first_tab_offset = offset
            offset += 1

        next_character = self._peek(offset)
        line_is_blank = next_character is None or next_character == "\n" or (
            next_character == "\r" and self._peek(offset + 1) == "\n"
        )
        line_is_comment = (
            next_character == "-" and self._peek(offset + 1) == "-"
        )

        if line_is_blank or line_is_comment:
            for _ in range(offset):
                self._advance()
            return []

        if first_tab_offset is not None:
            tab_column = self._column + first_tab_offset
            raise IndentationLexerError(
                f"Tab is not allowed in indentation at line {self._line}, "
                f"column {tab_column}",
                self._line,
                tab_column,
                expected_levels=tuple(self._indent_stack),
                character="\t",
            )

        indentation_width = offset
        for _ in range(indentation_width):
            self._advance()

        current_width = self._indent_stack[-1]
        if indentation_width > current_width:
            self._indent_stack.append(indentation_width)
            return [Token(TokenType.INDENT, None, self._line, 1)]
        if indentation_width == current_width:
            return []
        if indentation_width not in self._indent_stack:
            expected_levels = tuple(self._indent_stack)
            raise IndentationLexerError(
                f"Unmatched indentation width {indentation_width} at line "
                f"{self._line}, column 1; expected one of {expected_levels}",
                self._line,
                1,
                actual_width=indentation_width,
                expected_levels=expected_levels,
            )

        dedents: list[Token] = []
        while self._indent_stack[-1] > indentation_width:
            self._indent_stack.pop()
            dedents.append(Token(TokenType.DEDENT, None, self._line, 1))
        return dedents

    def _consume_symbol(self, token_type: TokenType, lexeme: str) -> Token:
        line = self._line
        column = self._column
        for _ in lexeme:
            self._advance()

        if lexeme in _GROUP_OPENERS:
            self._group_depth += 1
        elif lexeme in _GROUP_CLOSERS and self._group_depth > 0:
            self._group_depth -= 1

        return Token(token_type, lexeme, line, column)

    def _consume_comment(self) -> None:
        self._advance()
        self._advance()

        while not self._at_end():
            if self._peek() == "\n" or (
                self._peek() == "\r" and self._peek(1) == "\n"
            ):
                return
            self._advance()

    def _consume_identifier(self) -> Token:
        line = self._line
        column = self._column
        text = self._consume_identifier_text()
        token_type = keyword_type(text) or TokenType.IDENT

        if token_type is TokenType.TRUE:
            value: object = True
        elif token_type is TokenType.FALSE:
            value = False
        elif token_type is TokenType.NULL:
            value = None
        else:
            value = text

        return Token(token_type, value, line, column)

    def _consume_constant_identifier(self) -> Token:
        line = self._line
        column = self._column

        if not self._is_identifier_start(self._peek(1)):
            raise LexerError("#", line, column)

        self._advance()
        text = self._consume_identifier_text()
        return Token(TokenType.CONSTANT_IDENT, text, line, column)

    def _consume_identifier_text(self) -> str:
        start_index = self._index

        self._advance()
        while self._is_identifier_part(self._peek()):
            self._advance()

        return self._source[start_index : self._index]

    def _consume_string(self, delimiter: str) -> Token:
        line = self._line
        column = self._column

        self._advance()
        value: list[str] = []

        while not self._at_end():
            character = self._peek()
            if character == delimiter:
                self._advance()
                return Token(TokenType.STRING, "".join(value), line, column)
            if character in ("\n", "\r"):
                raise UnterminatedStringError(line, column, delimiter)
            if character == "\\":
                escape_line = self._line
                escape_column = self._column
                self._advance()
                escaped = self._peek()

                if escaped is None or escaped in ("\n", "\r"):
                    raise UnterminatedStringError(line, column, delimiter)
                if escaped not in _STRING_ESCAPES:
                    raise InvalidEscapeSequenceError(
                        escaped, escape_line, escape_column
                    )

                self._advance()
                value.append(_STRING_ESCAPES[escaped])
                continue

            value.append(self._advance())

        raise UnterminatedStringError(line, column, delimiter)

    def _consume_number(self) -> Token:
        start_index = self._index
        line = self._line
        column = self._column

        while self._is_decimal_digit(self._peek()):
            self._advance()

        is_decimal = (
            self._peek() == "."
            and self._peek(1) != "."
            and self._is_decimal_digit(self._peek(1))
        )
        if is_decimal:
            self._advance()
            while self._is_decimal_digit(self._peek()):
                self._advance()

        duration_suffix = self._duration_suffix()
        if duration_suffix is not None:
            for _ in duration_suffix:
                self._advance()
            return Token(
                TokenType.DURATION,
                self._source[start_index : self._index],
                line,
                column,
            )

        if self._peek() == "%":
            self._advance()
            return Token(
                TokenType.PERCENTAGE,
                self._source[start_index : self._index],
                line,
                column,
            )

        text = self._source[start_index : self._index]
        value = float(text) if is_decimal else self._decimal_integer(text)
        return Token(TokenType.NUMBER, value, line, column)

    def _duration_suffix(self) -> str | None:
        for suffix in _DURATION_SUFFIXES:
            if self._source.startswith(suffix, self._index) and not (
                self._is_identifier_part(self._peek(len(suffix)))
            ):
                return suffix
        return None

    @staticmethod
    def _decimal_integer(text: str) -> int:
        value = 0
        for character in text:
            value = value * 10 + ord(character) - ord("0")
        return value

    @staticmethod
    def _is_identifier_start(character: str | None) -> bool:
        return character is not None and (
            character == "_"
            or "a" <= character <= "z"
            or "A" <= character <= "Z"
        )

    @classmethod
    def _is_identifier_part(cls, character: str | None) -> bool:
        return cls._is_identifier_start(character) or cls._is_decimal_digit(character)

    @staticmethod
    def _is_decimal_digit(character: str | None) -> bool:
        return character is not None and "0" <= character <= "9"
