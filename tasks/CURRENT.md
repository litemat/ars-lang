# TASK 008 — Lexer: single-quoted string literals

## Goal

Implement basic ARS single-quoted string literals.

This milestone implements ONLY strings delimited by:

```ars
'...'
```

Examples:

```ars
'hello'
'ARS'
'node1.example.com'
''
```

Use the existing:

```text
TokenType.STRING
```

Do not implement double-quoted strings, escape sequences, f-strings, interpolation, multiline strings, parser semantics, or runtime string operations.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant string/literal/lexer sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all existing lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Later specifications may be consulted only for architectural awareness.

Do not implement later-version features.

---

# Existing lexer behavior

The lexer currently supports:

- source traversal;
- 1-based source positions;
- horizontal whitespace;
- LF / CRLF;
- NEWLINE;
- EOF;
- `--` comments;
- identifiers;
- keywords;
- true / false / null;
- constant identifiers;
- integers;
- decimal numbers;
- duration literals;
- percentage literals.

Preserve all existing behavior.

---

# Basic syntax

A single-quoted string begins with:

```text
'
```

and ends at the next valid closing:

```text
'
```

Example:

```ars
'hello'
```

must produce exactly one:

```text
STRING("hello")
```

token followed by EOF.

---

# Token value

Quotes are syntax and must NOT be part of the token value.

Example:

```ars
'hello'
```

must produce conceptually:

```python
Token(
    TokenType.STRING,
    "hello",
    line=1,
    column=1,
)
```

NOT:

```python
Token(
    TokenType.STRING,
    "'hello'",
    ...
)
```

---

# Empty strings

An empty string is valid:

```ars
''
```

Expected token:

```text
STRING("")
EOF
```

---

# Source position

The STRING token starts at the opening quote.

Example:

```text
"   'hello'"
```

must produce STRING at:

```text
line 1
column 4
```

The lexer must continue tracking the closing quote correctly so EOF position remains accurate.

---

# Ordinary contents

For this milestone, strings may contain ordinary characters that are not:

- the closing single quote;
- a physical newline;
- escape syntax requiring interpretation.

Examples that must work:

```ars
'hello world'
'api.example.com'
'/var/log/nginx/access.log'
'status = healthy'
'123'
'500ms'
'80%'
'func return if'
'-- this is text'
'#timeout'
```

These contents must NOT be recursively tokenized.

For example:

```ars
'500ms'
```

is:

```text
STRING("500ms")
```

NOT:

```text
DURATION("500ms")
```

Likewise:

```ars
'-- comment'
```

is STRING content, not a comment.

---

# Comment interaction

Comment markers inside strings have no lexical meaning.

Source:

```ars
'-- not a comment'
```

must produce:

```text
STRING("-- not a comment")
EOF
```

Source:

```ars
'hello' -- real comment
```

with a trailing newline must produce:

```text
STRING("hello")
NEWLINE
EOF
```

The comment begins only after the string is closed.

---

# Keyword interaction

String contents must not be classified as keywords.

Example:

```ars
'func'
'true'
'null'
```

must each emit STRING.

Do not emit:

```text
FUNC
TRUE
NULL
```

for content inside a string.

---

# Numeric/literal interaction

String contents must not invoke other literal scanners.

Examples:

```ars
'443'
'3.14'
'500ms'
'92.5%'
```

must all emit STRING.

---

# Physical newlines

Single-quoted strings are NOT multiline strings in this milestone.

Example source conceptually containing:

```text
'hello
world'
```

must fail lexically.

Do not allow the normal newline scanner to silently turn that into a multiline STRING.

Do not consume beyond the physical newline while searching for the closing quote.

---

# Unterminated strings

An opening quote without a closing quote is invalid.

Example:

```text
'hello
```

at EOF must produce a lexer-level error.

Do not silently emit:

```text
STRING("hello")
```

Do not silently consume EOF as a closing delimiter.

Prefer a clear lexer-specific diagnostic.

It is acceptable either to:

- extend the existing `LexerError`; or
- introduce a small specialized lexer exception such as `UnterminatedStringError`.

Do not create a large diagnostic framework in this milestone.

The error must retain useful source position information.

Prefer pointing to the opening quote.

---

# Unterminated string before newline

Example physical source:

```text
'hello\n
```

must fail as an unterminated single-quoted string before normal NEWLINE tokenization proceeds.

Do not continue scanning subsequent lines for a closing quote.

---

# Escapes are out of scope

Do NOT implement escape sequences yet.

Examples whose semantics are NOT part of this milestone:

```text
'it\'s'
'line\nbreak'
'\\server'
'\t'
'\x41'
'\u0041'
```

If the current ARS 0.0.1 specification defines escape syntax, acknowledge that it belongs to a later dedicated milestone.

Do not partially implement escapes.

If backslash handling must be explicitly defined to prevent accidental incorrect behavior, use the smallest temporary lexical behavior consistent with the current architecture and report the decision.

Do not silently claim escape support.

---

# Quote inside string

Because escape sequences are not implemented yet, an unescaped single quote terminates the string.

Conceptually:

```text
'abc'def
```

means the string closes after:

```text
abc
```

What follows is lexed normally.

Do not attempt to infer user intent.

---

# Adjacent strings

Two adjacent strings are two tokens.

Example:

```text
'a' 'b'
```

Expected:

```text
STRING("a")
STRING("b")
EOF
```

Do not concatenate adjacent strings lexically.

String concatenation, if it exists, belongs to parser/runtime semantics.

---

# Strings across newlines

Source:

```text
'a'\n'b'
```

must produce:

```text
STRING("a")
NEWLINE
STRING("b")
EOF
```

with correct positions.

---

# CRLF

A completed string followed by CRLF must preserve current newline normalization.

Source:

```text
'a'\r\n'b'
```

Expected:

```text
STRING("a")
NEWLINE
STRING("b")
EOF
```

Exactly one NEWLINE for CRLF.

---

# Recommended implementation shape

A small helper such as:

```python
def _consume_single_quoted_string(self) -> Token:
    ...
```

is appropriate.

Conceptually:

```text
remember opening position
consume opening quote

while not EOF:
    if current is closing quote:
        consume closing quote
        return STRING

    if current is physical newline:
        raise unterminated-string error

    consume ordinary character

EOF before closing quote:
    raise unterminated-string error
```

Prefer using an exact source slice or a simple character accumulator.

Keep the existing cursor-based lexer architecture.

---

# Scanner priority

When the current character is:

```text
'
```

the lexer must enter string scanning immediately.

Once inside the string scanner, contents such as:

```text
--
#
500ms
%
func
true
```

must be treated as string content rather than invoking their normal scanners.

---

# Exact string contents

Preserve content exactly for supported ordinary characters.

Example:

```ars
'hello   world'
```

must retain:

```text
"hello   world"
```

including repeated spaces.

Example:

```ars
'  hello  '
```

must retain leading/trailing spaces inside the quotes.

Do not trim string values.

---

# Explicitly out of scope

Do NOT implement:

- double-quoted strings;
- escape sequences;
- backslash decoding;
- f-strings;
- interpolation;
- `${...}`;
- `{...}` interpolation;
- multiline strings;
- triple quotes;
- raw strings;
- string concatenation;
- string operators;
- string methods;
- parser string expressions;
- runtime strings beyond token values;
- punctuation unrelated to current lexing;
- INDENT;
- DEDENT;
- parser;
- AST;
- validator;
- interpreter;
- runtime;
- WARN;
- networking;
- concurrency.

Do not begin the next milestone.

---

# Tests

Add focused tests under:

```text
tests/lexer/
```

Prefer:

```text
tests/lexer/test_single_quoted_strings.py
```

At minimum cover the following.

---

## Basic string

Source:

```text
"'hello'"
```

Expected:

```text
STRING("hello")
EOF
```

---

## Empty string

Source:

```text
"''"
```

Expected:

```text
STRING("")
EOF
```

---

## Spaces in string

Source:

```text
"'hello world'"
```

Expected:

```text
STRING("hello world")
EOF
```

---

## Preserve internal whitespace

Source:

```text
"'  hello   world  '"
```

must retain exact internal string contents.

---

## Position tracking

Source:

```text
"   'hello'"
```

STRING must begin at:

```text
line 1
column 4
```

Verify EOF position.

---

## Multiple strings

Source:

```text
"'one' 'two' 'three'"
```

Expected:

```text
STRING("one")
STRING("two")
STRING("three")
EOF
```

Verify positions.

---

## Strings and newline

Source:

```text
"'one'\n'two'"
```

Expected:

```text
STRING("one")
NEWLINE
STRING("two")
EOF
```

Verify all positions.

---

## CRLF

Source:

```text
"'one'\r\n'two'"
```

Expected exactly one NEWLINE between the two STRING tokens.

---

## Comment-looking content

Source:

```text
"'-- not a comment'"
```

Expected:

```text
STRING("-- not a comment")
EOF
```

---

## Real comment after string

Source:

```text
"'hello' -- comment\n"
```

Expected:

```text
STRING("hello")
NEWLINE
EOF
```

---

## Keyword-looking content

Sources:

```text
"'func'"
"'true'"
"'null'"
```

must each produce STRING.

---

## Numeric-looking content

Sources:

```text
"'443'"
"'3.14'"
"'500ms'"
"'92.5%'"
```

must each produce STRING.

---

## Constant-looking content

Source:

```text
"'#timeout'"
```

must produce:

```text
STRING("#timeout")
EOF
```

---

## Path-like content

Source:

```text
"'/var/log/nginx/access.log'"
```

must preserve the path exactly.

---

## Unterminated at EOF

Source:

```text
"'hello"
```

must raise a lexer-level unterminated-string error.

Verify useful source location information.

---

## Unterminated before LF

Source containing:

```text
'hello\n
```

must fail before accepting the newline as part of the string.

---

## Unterminated before CRLF

Equivalent CRLF form must also fail correctly.

---

## Existing literal regression

Ensure existing:

```text
500ms
92.5%
443
true
#timeout
```

outside strings continue to produce their existing token types.

---

## Regression

Run the entire test suite.

All previous tests for:

- token model;
- lexer foundation;
- comments;
- identifiers;
- keywords;
- constant identifiers;
- numbers;
- durations;
- percentages;

must continue to pass.

---

# Completion criteria

The task is complete when:

1. Basic `'...'` strings work.
2. Empty strings work.
3. Quotes are excluded from token values.
4. Internal whitespace is preserved.
5. Contents are not recursively tokenized.
6. `--` inside strings is not a comment.
7. Numeric/duration/percentage-looking contents remain STRING.
8. Physical newlines cannot occur inside these strings.
9. Unterminated strings produce lexer-level errors.
10. Positions remain correct.
11. CRLF behavior remains correct.
12. No escape semantics were implemented.
13. No double-quoted or f-string syntax was implemented.
14. Full test suite passes.
15. No next milestone was implemented.

---

# Completion response

Report:

## Implemented

What was added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Decisions

Only decisions authorized by this task/specification.

## Ambiguities

Any specification ambiguity discovered.

## Next milestone

`Lexer: double-quoted string literals`

Do not implement it.
