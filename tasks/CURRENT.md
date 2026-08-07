# TASK 016 — Parser foundation and token cursor

## Goal

Create the foundational ARS parser infrastructure without implementing ARS grammar yet.

This milestone implements ONLY:

- Parser object;
- token-stream ownership;
- current token access;
- bounded lookahead;
- token advancement;
- token checks;
- conditional token matching;
- required-token expectation;
- parser-level diagnostics;
- EOF-safe cursor behavior.

Do NOT parse expressions, statements, programs, blocks, literals, identifiers, assignments, functions, conditions, loops, or any other ARS syntax yet.

After this task:

```text
ARS source
    ↓
Lexer
    ↓
list[Token]
    ↓
Parser cursor infrastructure
    ↓
[grammar parsing comes later]
```

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- parser/error sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- `docs/grammar/GRAMMAR.md` only where relevant to parser architecture
- `ars/tokens.py`
- `ars/ast.py`
- existing `ars/parser.py`
- focused lexer/AST tests only where needed

Current target remains:

```text
ARS 0.0.1
```

Do not implement ARS 0.0.2 / 0.0.3 features.

---

# Architectural responsibility

The lexer owns:

```text
source → tokens
```

The parser will own:

```text
tokens → AST
```

This milestone implements only the reusable token navigation layer needed by that parser.

Do not make Parser re-lex source text.

Preferred construction:

```python
Parser(tokens)
```

where `tokens` is the sequence already produced by:

```python
Lexer(source).tokenize()
```

Do not make the parser depend on Lexer internals.

---

# Parser

Create:

```python
class Parser:
    ...
```

in:

```text
ars/parser.py
```

It owns:

- the provided token sequence;
- the current token index.

A reasonable internal state is:

```python
self._tokens
self._index
```

Names may differ.

No global parser state.

Each Parser instance must be isolated.

---

# Token sequence contract

The completed lexer guarantees:

```text
exactly one EOF
EOF is the final token
```

The Parser may rely on this normal contract.

However, parser cursor code must still be defensive enough that ordinary cursor operations do not produce raw:

```text
IndexError
```

when EOF is reached.

Do not build an elaborate token-stream validation framework in this milestone.

---

# Initial cursor

Immediately after:

```python
parser = Parser(tokens)
```

the current token must be:

```text
tokens[0]
```

The parser must not consume anything during construction.

---

# current()

Provide a method conceptually equivalent to:

```python
current() -> Token
```

It returns the current token without consuming it.

Example stream:

```text
IDENT
COLON
NUMBER
EOF
```

at index 0:

```text
current() -> IDENT
```

Repeated calls must not move the cursor.

---

# peek()

Provide bounded lookahead conceptually equivalent to:

```python
peek(offset: int = 1) -> Token
```

Examples at index 0:

```text
peek(0) -> current token
peek(1) -> next token
peek(2) -> token after next
```

Lookahead must not consume anything.

If lookahead extends beyond the token stream, return the final EOF token rather than raising raw IndexError.

Do not fabricate arbitrary synthetic non-EOF tokens.

Negative lookbehind is NOT required.

If negative offsets are unsupported, fail clearly rather than silently applying Python negative indexing.

---

# advance()

Provide:

```python
advance() -> Token
```

Semantics:

1. return the current token;
2. advance the parser cursor to the next token when possible.

Example:

```text
IDENT COLON NUMBER EOF
^
```

calling:

```python
advance()
```

returns IDENT and leaves:

```text
IDENT COLON NUMBER EOF
      ^
```

Calling advance when current token is EOF must remain safe.

Preferred behavior:

```text
advance() at EOF returns EOF
cursor remains at EOF
```

Do not increment indefinitely beyond EOF.

This makes future parser loops safer.

---

# check()

Provide token-type inspection conceptually equivalent to:

```python
check(token_type: TokenType) -> bool
```

It returns whether the current token has that type.

Example:

```text
current = IDENT
```

then:

```python
check(TokenType.IDENT) -> True
check(TokenType.NUMBER) -> False
```

It must not consume the token.

---

# Optional multi-type check

If clean and useful, `check` may support:

```python
check(TokenType.IDENT, TokenType.NUMBER)
```

to mean:

```text
current token is any of these types
```

However, do not complicate the API solely for hypothetical convenience.

A single-type `check()` is sufficient for this milestone.

Follow the simplest architecture that will support upcoming parser tasks.

---

# match()

Provide conditional consumption conceptually equivalent to:

```python
match(*types: TokenType) -> bool
```

Behavior:

- if current token matches one of the supplied types:
  - consume it;
  - return True;

- otherwise:
  - consume nothing;
  - return False.

Example:

```text
current = NEWLINE
```

then:

```python
match(TokenType.NEWLINE)
```

returns:

```text
True
```

and advances.

Example:

```text
current = IDENT
```

then:

```python
match(TokenType.NEWLINE)
```

returns:

```text
False
```

and cursor remains unchanged.

Supporting multiple types is useful here:

```python
match(TokenType.TRUE, TokenType.FALSE)
```

is appropriate.

---

# expect()

Provide required-token consumption conceptually equivalent to:

```python
expect(
    token_type: TokenType,
    message: str | None = None,
) -> Token
```

If current token has the expected type:

- consume it;
- return that token.

If current token has another type:

- raise ParserError;
- do NOT return a token.

Example:

```text
current = COLON
```

then:

```python
expect(TokenType.COLON)
```

returns COLON and advances.

---

# ParserError

Create a parser-specific error type:

```python
class ParserError(Exception):
    ...
```

It must be distinct from:

```text
LexerError
```

because lexical and grammatical failures belong to different stages.

The parser must not throw LexerError for parser failures.

---

# ParserError information

ParserError should preserve useful structured information.

At minimum:

```text
line
column
```

from the token at which parsing failed.

Prefer also retaining:

```text
actual token
expected token type
message
```

where cleanly appropriate.

For example:

```python
error.token
error.line
error.column
error.expected
```

Exact field names may follow project style.

Do not build a large diagnostic framework yet.

---

# Default expect diagnostic

If:

```python
expect(TokenType.COLON)
```

is called while current token is:

```text
NUMBER(10)
```

a useful message is conceptually:

```text
Expected COLON, found NUMBER at line 1, column 7
```

Exact formatting may differ.

The important requirements are:

- expected type is understandable;
- actual type is understandable;
- source position is included;
- no raw assertion/index exception leaks.

---

# Custom expect diagnostic

Allow future grammar code to provide a more useful contextual message if the API remains simple.

Example future usage:

```python
expect(
    TokenType.COLON,
    "Expected ':' after if condition",
)
```

The resulting ParserError should still retain source position.

Do not implement any such grammar call now.

Only make the primitive possible.

---

# EOF behavior

EOF handling is critical.

For:

```text
IDENT EOF
```

after consuming IDENT:

```python
current()
```

must return EOF.

Then:

```python
advance()
advance()
advance()
```

must remain safe and continue returning/staying at EOF.

Do not let `_index` escape valid bounds.

---

# expect() at EOF

If the parser expects anything except EOF while current is EOF:

```python
expect(TokenType.RPAREN)
```

it must raise ParserError positioned at EOF.

This will later produce useful diagnostics for incomplete syntax.

---

# expect EOF

This is valid:

```python
expect(TokenType.EOF)
```

while current is EOF.

It should return EOF safely.

Afterward the parser remains at EOF.

---

# lookahead at EOF

If current is EOF:

```python
peek()
peek(2)
peek(100)
```

should safely yield the EOF token.

This prevents grammar code from requiring repetitive boundary conditions.

---

# is_at_end()

A helper such as:

```python
is_at_end() -> bool
```

is useful and recommended.

It returns:

```text
current token type == EOF
```

It must not consume anything.

Do not derive parser completion from raw index arithmetic when EOF already expresses this state.

---

# previous()

A helper conceptually equivalent to:

```python
previous() -> Token
```

may be implemented ONLY if upcoming cursor logic genuinely needs it and it stays unambiguous.

It is not mandatory in this milestone.

Do not add cursor API surface merely because other language parsers often have it.

---

# No parse() semantics yet

Do NOT implement meaningful:

```python
parse()
```

yet.

If an existing skeleton already defines `parse()`, leave it unimplemented or minimal according to the current repository conventions.

Do not make it return an empty Program regardless of tokens, because that would falsely imply successful grammar parsing.

Prefer not to expose fake parsing behavior.

---

# No literal parsing yet

Even though AST nodes already exist, do NOT implement:

```text
NUMBER -> NumberLiteral
STRING -> StringLiteral
IDENT -> Identifier
```

yet.

That is the NEXT milestone.

This task tests parser infrastructure independently.

---

# No NEWLINE skipping policy yet

Do NOT globally decide:

```text
skip all NEWLINE automatically
```

inside the cursor.

NEWLINE is meaningful syntax for the future statement parser.

Cursor primitives must expose it normally.

A future grammar layer will explicitly consume or skip NEWLINE where appropriate.

---

# No INDENT/DEDENT skipping

Likewise:

```text
INDENT
DEDENT
```

must remain ordinary visible parser tokens.

Do not hide them in:

```text
advance
current
peek
match
expect
```

Block parsing will consume them explicitly later.

---

# No comment handling

Comments already disappear in the lexer.

Parser code must not reimplement comment behavior.

---

# No source-text parsing

Parser must operate on tokens.

Do NOT inspect original source characters to answer questions such as:

```text
was this token preceded by spaces?
was this token written with single quotes?
```

That information is intentionally outside the current AST/parser contract unless stored in tokens.

---

# Input mutability

Prefer storing the tokens in an immutable form internally, for example:

```python
tuple(tokens)
```

This prevents outside mutation from changing the parser stream midway through parsing.

If the project's existing convention uses another safe representation, follow it.

Do not mutate the caller's token list.

---

# Parser instance isolation

Two parser instances created from different token streams must not influence each other.

Avoid module-level cursor state.

---

# Determinism

Given the same token stream and same sequence of cursor operations, behavior must be deterministic.

No hidden global state.

---

# Empty ARS source

The lexer represents an empty source as:

```text
EOF
```

Therefore Parser constructed from tokens for:

```text
""
```

starts immediately at EOF.

All cursor operations must behave safely.

---

# Recommended implementation shape

Conceptually:

```python
class ParserError(Exception):
    ...


class Parser:
    def __init__(self, tokens):
        ...

    def current(self) -> Token:
        ...

    def peek(self, offset: int = 1) -> Token:
        ...

    def advance(self) -> Token:
        ...

    def check(self, token_type: TokenType) -> bool:
        ...

    def match(self, *types: TokenType) -> bool:
        ...

    def expect(
        self,
        token_type: TokenType,
        message: str | None = None,
    ) -> Token:
        ...

    def is_at_end(self) -> bool:
        ...
```

This is conceptual guidance.

Keep implementation small and explicit.

Do not introduce a parser framework.

---

# No external parser libraries

Do NOT add dependencies such as:

```text
Lark
PLY
ANTLR
pyparsing
parsimonious
```

ARS parser will be owned directly by the project.

Later architecture remains:

```text
recursive descent statements
+
Pratt expressions
```

but neither is implemented yet.

---

# Tests

Add focused tests under:

```text
tests/parser/
```

Prefer:

```text
tests/parser/test_parser_cursor.py
```

Create the directory if required.

Tests should create small Token sequences directly where practical.

They do not need to invoke Lexer for every cursor primitive.

A small integration test with Lexer is also useful.

---

# Required tests

## Initial current token

Given:

```text
IDENT
COLON
NUMBER
EOF
```

verify current is IDENT.

---

## current does not consume

Call `current()` repeatedly.

Cursor must remain unchanged.

---

## peek default

At IDENT:

```text
peek() -> COLON
```

without consuming.

---

## peek arbitrary positive offset

Verify:

```text
peek(2)
```

returns the expected token.

---

## peek(0)

Should return the current token if this API is supported.

---

## peek beyond EOF

Large positive lookahead must safely return EOF.

No IndexError.

---

## negative peek

If negative offset is not supported, verify it fails clearly.

Do not allow accidental Python negative indexing.

A `ValueError` or focused parser-related error is acceptable for misuse of the cursor API.

This is programmer misuse, not an ARS syntax error, so do not necessarily produce ParserError.

---

## advance

Verify advance:

- returns old current token;
- moves to next token.

---

## repeated advance

Advance through the whole stream and verify sequence.

---

## advance at EOF

Verify repeated calls remain safely at EOF.

---

## check true

Verify correct token type returns True.

---

## check false

Verify wrong token type returns False.

No consumption.

---

## match success

Verify successful match:

- returns True;
- consumes exactly one token.

---

## match failure

Verify unsuccessful match:

- returns False;
- consumes nothing.

---

## match multiple token types

Verify:

```python
match(TokenType.TRUE, TokenType.FALSE)
```

works if multiple types are supported.

---

## expect success

Verify expect:

- returns expected token;
- advances exactly once.

---

## expect failure

Verify wrong token raises ParserError.

Check:

```text
line
column
expected
actual token information
```

according to implementation.

---

## custom expect message

Verify a supplied custom message is retained in the resulting diagnostic while source position remains available.

---

## expect at EOF

Expecting a non-EOF token at EOF must raise ParserError at EOF position.

---

## expect EOF

Expecting EOF at EOF succeeds safely.

---

## is_at_end false

Before EOF:

```text
False
```

---

## is_at_end true

At EOF:

```text
True
```

---

## NEWLINE is visible

Stream containing:

```text
IDENT NEWLINE IDENT EOF
```

must expose NEWLINE normally.

No automatic skipping.

---

## INDENT/DEDENT are visible

Verify cursor methods do not hide these structural tokens.

---

## empty source integration

Use:

```python
Lexer("").tokenize()
```

to construct Parser.

Verify it begins and remains at EOF safely.

---

## Lexer integration

Use a tiny existing valid ARS source such as:

```ars
value: 10
```

Then:

```text
Lexer
  ↓
tokens
  ↓
Parser
```

Verify cursor sees:

```text
IDENT
COLON
NUMBER
EOF
```

without implementing grammar parsing.

---

## Parser isolation

Create two Parser instances with different streams.

Advancing one must not affect the other.

---

## Caller token mutation isolation

If parser copies/converts the provided sequence internally, verify mutating the original list after construction does not change Parser behavior.

---

# Existing regressions

Run the full test suite.

The following completed layers must remain green:

```text
SOURCE → LEXER → TOKENS ✅
AST DATA MODEL ✅
```

Parser infrastructure must not modify lexer or AST semantics.

---

# Explicitly out of scope

Do NOT implement:

- `parse() -> Program`;
- literal expressions;
- Identifier expression parsing;
- expression parser;
- Pratt parser;
- prefix parsing;
- infix parsing;
- precedence;
- assignment parsing;
- constant declarations;
- functions;
- calls;
- member access;
- lists;
- blocks;
- `if`;
- `return`;
- loops;
- `collect`;
- `except`;
- `when`;
- parser recovery;
- multi-error diagnostics;
- validator;
- interpreter;
- runtime;
- WARN;
- networking;
- concurrency.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. Parser exists.
2. Parser owns an isolated token stream.
3. current() works.
4. peek() works and is EOF-safe.
5. advance() works and is EOF-safe.
6. check() works without consuming.
7. match() conditionally consumes.
8. expect() consumes required tokens.
9. ParserError exists separately from lexer errors.
10. ParserError retains useful source position.
11. EOF behavior is deterministic.
12. NEWLINE/INDENT/DEDENT remain visible.
13. empty source is safe.
14. Parser instances are isolated.
15. no ARS grammar parsing was implemented.
16. parser tests pass.
17. full existing suite passes.

---

# Completion response

Report:

## Implemented

Exact parser infrastructure implemented.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Cursor semantics

Briefly confirm EOF/current/peek/advance/match/expect behavior.

## Decisions

Only decisions authorized by this task.

## Ambiguities

Any parser infrastructure ambiguity found.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PARSER CURSOR ✅
GRAMMAR PARSING ❌
```

## Next milestone

`Parser: primary literals and identifiers`

Do not implement it.
