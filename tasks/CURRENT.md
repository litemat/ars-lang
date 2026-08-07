# TASK 009 — Lexer: double-quoted string literals

## Goal

Extend ARS string literal lexing to support double-quoted strings:

```ars
"hello"
"ARS"
"node1.example.com"
""
```

The lexer already supports single-quoted strings:

```ars
'hello'
```

This milestone adds ONLY double-quoted string delimiters and should reuse/generalize the existing string-scanning implementation.

Do not implement escape sequences, f-strings, interpolation, multiline strings, parser semantics, or runtime string behavior.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant string/lexer sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all existing lexer tests
- especially the single-quoted string tests from the previous milestone

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement features from later versions.

---

# Existing behavior

The lexer currently supports:

- source traversal;
- 1-based positions;
- whitespace;
- LF / CRLF;
- NEWLINE;
- EOF;
- `--` comments;
- identifiers;
- keywords;
- booleans/null;
- constant identifiers;
- numbers;
- durations;
- percentages;
- single-quoted strings.

Preserve all existing behavior.

---

# Double-quoted string syntax

A double-quoted string starts with:

```text
"
```

and ends at the next:

```text
"
```

Example:

```ars
"hello"
```

must produce:

```text
STRING("hello")
EOF
```

using the existing:

```text
TokenType.STRING
```

Do not create a separate:

```text
DOUBLE_STRING
```

token type.

---

# Token value

Delimiter quotes are syntax and must NOT be included in the token value.

Example:

```ars
"hello"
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

not:

```python
Token(
    TokenType.STRING,
    '"hello"',
    ...
)
```

---

# Empty double-quoted string

This is valid:

```ars
""
```

Expected:

```text
STRING("")
EOF
```

---

# Single and double quotes share semantics

For this milestone:

```ars
'hello'
```

and:

```ars
"hello"
```

represent the same lexical STRING category.

Their delimiter choice is not preserved in the token value.

Both produce conceptually:

```text
STRING("hello")
```

Do not introduce different runtime types or token categories.

---

# Reuse existing string scanner

IMPORTANT:

Do not duplicate the current single-quoted string scanner into a second nearly identical implementation.

Generalize the existing scanner where practical.

Preferred conceptual shape:

```python
def _consume_string(self, quote: str) -> Token:
    ...
```

or equivalent.

Then:

```text
' -> _consume_string("'")
" -> _consume_string('"')
```

The exact method signature may differ if the existing architecture suggests a cleaner design.

The objective is ONE string-scanning implementation with a configurable delimiter.

---

# Quote nesting

The opposite quote type is ordinary string content.

Therefore:

```ars
"it's healthy"
```

must produce:

```text
STRING("it's healthy")
```

because `'` does not terminate a double-quoted string.

Likewise:

```ars
'status = "healthy"'
```

must produce:

```text
STRING('status = "healthy"')
```

because `"` does not terminate a single-quoted string.

This must work WITHOUT escape sequences.

---

# Same delimiter terminates

Without escape support, the same delimiter closes the string.

Example:

```text
"hello"world
```

means:

```text
STRING("hello")
IDENT("world")
EOF
```

provided the remaining source is otherwise valid.

Do not attempt to infer that the quote was intended as string content.

---

# Comments inside strings

Comment markers remain plain text inside both string forms.

Example:

```ars
"-- not a comment"
```

Expected:

```text
STRING("-- not a comment")
EOF
```

Likewise:

```ars
'-- not a comment'
```

must retain existing behavior.

A real comment only begins after the string closes:

```ars
"hello" -- real comment
```

---

# Literal-looking contents

All existing token syntax inside strings remains string content.

Examples:

```ars
"443"
"3.14"
"500ms"
"92.5%"
"#timeout"
"func"
"true"
"1..1000"
```

must each produce STRING.

Do not recursively lex the contents.

---

# Physical newlines

Double-quoted strings are NOT multiline strings.

This source:

```text
"hello
world"
```

must fail lexically.

Do not continue searching across physical lines for the closing quote.

The same behavior must continue to apply to single-quoted strings.

---

# Unterminated strings

An opening double quote without a matching closing quote must produce the same kind of lexer-level string error used for single-quoted strings.

Example:

```text
"hello
```

must fail.

Prefer preserving the same error type and source-position semantics already introduced by TASK 008.

Do not create a redundant second error class solely for double quotes.

The diagnostic should identify the opening string position consistently.

---

# CRLF

Completed strings followed by CRLF must preserve existing newline normalization.

Source:

```text
"one"\r\n"two"
```

Expected:

```text
STRING("one")
NEWLINE
STRING("two")
EOF
```

Exactly one NEWLINE token for CRLF.

---

# Exact contents

Preserve string contents exactly.

Example:

```ars
"  hello   world  "
```

must retain:

```text
"  hello   world  "
```

as the token value contents, excluding only the outer delimiter quotes.

Do not trim or normalize internal whitespace.

---

# Adjacent strings

Source:

```text
"one" "two"
```

must produce:

```text
STRING("one")
STRING("two")
EOF
```

Do not concatenate them lexically.

Likewise mixed delimiters:

```text
'one' "two"
```

must produce two STRING tokens.

---

# Mixed quote tests

These must work:

```ars
"it's working"
```

→

```text
STRING("it's working")
```

and:

```ars
'status = "healthy"'
```

→ a STRING whose value is:

```text
status = "healthy"
```

Do not require escaping the opposite delimiter.

---

# Escape sequences remain out of scope

Do NOT implement semantics for:

```text
"\n"
"\t"
"\""
"\\"
'\n'
'\''
```

If the current implementation treats backslash as an ordinary character until a later escape milestone, preserve that temporary behavior consistently.

Do not claim escape decoding support.

Do not add partial escape decoding.

---

# f-strings remain out of scope

Do NOT implement:

```ars
f"hello {name}"
f'hello {name}'
```

Do not reserve `f` specially as part of this task.

At the current lexer level:

```text
f"hello"
```

may naturally tokenize as:

```text
IDENT("f")
STRING("hello")
```

until the dedicated f-string/parser milestone.

That is acceptable.

Do not prematurely introduce an FSTRING token.

---

# Position tracking

STRING token position always points to the opening delimiter.

Example:

```text
   "hello"
```

must produce STRING beginning at:

```text
line 1
column 4
```

Example:

```text
\n  "hello"
```

must produce:

```text
NEWLINE
STRING(...)
EOF
```

with STRING at:

```text
line 2
column 3
```

EOF position must remain correct.

---

# Recommended implementation

Prefer generalizing the previous single-quoted scanner.

Conceptually:

```text
current character is quote delimiter
        ↓
remember opening line/column
        ↓
consume delimiter
        ↓
scan until matching same delimiter
        ↓
other quote type is ordinary content
        ↓
physical newline before close -> error
EOF before close -> error
        ↓
consume closing delimiter
        ↓
emit STRING
```

Avoid duplicated source traversal logic.

---

# Explicitly out of scope

Do NOT implement:

- escape decoding;
- backslash semantics;
- f-strings;
- interpolation;
- expression interpolation;
- multiline strings;
- triple quotes;
- raw strings;
- string concatenation;
- parser;
- AST;
- validator;
- interpreter;
- runtime string methods;
- INDENT;
- DEDENT;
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
tests/lexer/test_double_quoted_strings.py
```

or refactor shared string tests only if that remains focused and improves clarity.

At minimum cover the following.

---

## Basic double-quoted string

Source:

```text
"hello"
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
""
```

Expected:

```text
STRING("")
EOF
```

---

## Internal whitespace

Source:

```text
"  hello   world  "
```

must preserve exact contents.

---

## Position

Source:

```text
   "hello"
```

STRING starts at:

```text
line 1
column 4
```

---

## Multiple double-quoted strings

Source:

```text
"one" "two" "three"
```

Expected three STRING tokens and EOF.

---

## Mixed delimiter strings

Source:

```text
'one' "two" 'three'
```

must produce three STRING tokens.

---

## Single quote inside double string

Source:

```text
"it's healthy"
```

must produce one STRING containing:

```text
it's healthy
```

---

## Double quote inside single string

Source:

```text
'status = "healthy"'
```

must remain one STRING.

---

## Comment-looking content

Source:

```text
"-- not a comment"
```

must remain STRING content.

---

## Real comment following string

Source:

```text
"hello" -- comment\n
```

Expected:

```text
STRING("hello")
NEWLINE
EOF
```

---

## Literal-looking contents

Test at least:

```text
"443"
"500ms"
"92.5%"
"#timeout"
"true"
```

Each must emit STRING.

---

## Newline-separated strings

Source:

```text
"one"\n"two"
```

Expected:

```text
STRING("one")
NEWLINE
STRING("two")
EOF
```

Verify positions.

---

## CRLF

Source:

```text
"one"\r\n"two"
```

must emit exactly one NEWLINE.

---

## Unterminated at EOF

Source:

```text
"hello
```

must raise the existing string-level lexer error.

---

## Unterminated before LF

A physical newline before the closing quote must produce an unterminated-string error.

---

## Unterminated before CRLF

Equivalent behavior for CRLF.

---

## Existing single-quoted behavior

All existing TASK 008 single-quoted tests must continue to pass.

Explicitly verify at least:

```ars
'hello'
'-- text'
'500ms'
''
```

remain unchanged.

---

## Regression

Run the entire test suite.

All previous lexer milestones must remain green.

---

# Completion criteria

The task is complete when:

1. `"..."` strings work.
2. Empty double strings work.
3. Both quote styles emit TokenType.STRING.
4. Outer quotes are excluded from token values.
5. Single quote is ordinary content inside double quotes.
6. Double quote is ordinary content inside single quotes.
7. Existing single-quoted behavior remains unchanged.
8. Comment syntax inside strings remains text.
9. Physical newlines remain invalid inside strings.
10. Unterminated strings use consistent diagnostics.
11. String scanning logic is reused/generalized rather than duplicated.
12. No escapes were implemented.
13. No f-string support was implemented.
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

`Lexer: string escape sequences`

Do not implement it.
