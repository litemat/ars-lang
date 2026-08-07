# TASK 010 — Lexer: string escape sequences

## Goal

Add escape-sequence decoding to existing ARS string literals.

ARS currently supports:

```ars
'...'
"..."
```

This milestone adds a deliberately small escape set for ARS 0.0.1:

```text
\\   backslash
\'   single quote
\"   double quote
\n   newline
\r   carriage return
\t   tab
```

The lexer must decode these sequences into the resulting `Token.value`.

Do not implement f-strings, interpolation, Unicode escapes, hexadecimal escapes, raw strings, multiline strings, parser functionality, or runtime string operations.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant string/escape sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all existing string lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

If the authoritative ARS 0.0.1 specification explicitly defines a different escape set, do not silently override it.

Report the conflict before expanding semantics beyond this task.

---

# Existing string behavior

The lexer already supports:

```ars
'hello'
"hello"
''
""
```

using:

```text
TokenType.STRING
```

Both delimiter types share the same generalized string-scanning behavior.

Preserve that architecture.

Do not create separate escape implementations for single-quoted and double-quoted strings.

---

# Core principle

String token values represent the decoded string value.

Example source:

```ars
"hello\nworld"
```

must produce conceptually:

```python
Token(
    TokenType.STRING,
    "hello\nworld",
    line=1,
    column=1,
)
```

where the token value contains an actual newline character.

The token value must NOT remain:

```text
hello\nworld
```

with a literal backslash and `n`.

---

# Supported escapes

Implement exactly the following escape sequences unless the current 0.0.1 specification explicitly says otherwise.

## Backslash

Source:

```ars
"\\"
```

Value:

```text
\
```

---

## Single quote

Source:

```ars
'it\'s healthy'
```

Value:

```text
it's healthy
```

It must NOT terminate the single-quoted string.

---

## Double quote

Source:

```ars
"status = \"healthy\""
```

Value:

```text
status = "healthy"
```

It must NOT terminate the double-quoted string.

---

## Newline escape

Source:

```ars
"line1\nline2"
```

Token value contains:

```text
line1
line2
```

with one actual newline character between them.

IMPORTANT:

This is NOT a physical source newline.

The source file remains one physical line.

---

## Carriage return escape

Source:

```ars
"a\rb"
```

Token value contains an actual:

```text
\r
```

character.

---

## Tab escape

Source:

```ars
"key\tvalue"
```

Token value contains an actual tab character.

---

# Escapes work in both delimiter styles

The escape decoder is shared.

Examples:

```ars
"it's fine"
```

requires no escape because `'` is not the delimiter.

Likewise:

```ars
'status = "healthy"'
```

requires no escape.

However these also work:

```ars
"quote: \""
'quote: \''
```

Do not make escape availability depend unnecessarily on delimiter choice.

---

# Escaped delimiter

An escaped delimiter must NOT terminate the string.

Example:

```ars
'it\'s working'
```

must produce exactly one STRING token.

Likewise:

```ars
"say \"hello\""
```

must produce exactly one STRING token.

---

# Escaped backslash before delimiter

Correctly process sequences such as:

```ars
"c:\\temp"
```

Value conceptually:

```text
c:\temp
```

Do not treat the second backslash as beginning another unrelated token.

Escape handling occurs inside the string scanner.

---

# Unknown escape sequences

Unknown escape sequences are invalid in ARS 0.0.1 for this milestone.

Examples:

```text
\q
\x
\u
\z
```

must produce a lexer-level string/escape error.

Do NOT silently:

- remove the backslash;
- preserve the sequence unchanged;
- interpret it like Python;
- invent additional escapes.

Example:

```ars
"hello\qworld"
```

must fail lexically.

---

# Error diagnostics

Prefer a focused lexer-level error such as:

```python
InvalidEscapeSequenceError
```

if the current lexer error architecture supports adding a small dedicated error cleanly.

Otherwise extend the existing lexer error model consistently.

The error should retain useful location information.

Prefer the location of the backslash starting the invalid escape.

Conceptually:

```text
Invalid escape sequence \q at line 1, column 7
```

Exact wording may follow existing project conventions.

Do not expose raw Python exceptions.

---

# Backslash at EOF

Example:

```text
"hello\
```

with no following character and no closing quote must fail lexically.

It must not:

- cause `IndexError`;
- silently ignore the backslash;
- produce a partial STRING.

Use the existing unterminated-string/error architecture consistently.

---

# Backslash before physical newline

Do NOT introduce source line continuation.

This physical source:

```text
"hello\
world"
```

must remain invalid.

A backslash immediately followed by a physical LF or CRLF does NOT make the string multiline.

ARS single/double quoted strings remain single-line lexical constructs.

Do not consume a physical newline as an escape continuation.

---

# Escaped newline versus physical newline

These are different.

Valid:

```text
"hello\nworld"
```

where `\n` is two source characters.

Invalid:

```text
"hello
world"
```

where an actual physical newline appears before the closing quote.

Preserve this distinction explicitly.

---

# Comments inside escaped strings

Existing behavior remains.

Example:

```ars
"-- still text\nnext"
```

is one STRING.

The `--` inside the string is not a comment.

The decoded `\n` does not cause comment scanning or NEWLINE token emission because it exists only in the string value.

---

# NEWLINE token interaction

This is critical.

Source:

```ars
"one\ntwo"
```

must produce:

```text
STRING("one<decoded-newline>two")
EOF
```

It must NOT produce:

```text
STRING("one")
NEWLINE
STRING("two")
```

because the newline exists only in the decoded value.

Only physical source line endings emit:

```text
TokenType.NEWLINE
```

---

# Source positions

Escape decoding must not alter source-coordinate tracking.

Example source:

```text
"ab\ncd" next
```

The source contains four characters for:

```text
ab\n
```

before `c`:

```text
a
b
\
n
```

The lexer cursor must advance according to SOURCE characters, not decoded value length.

Do not update source columns based on resulting decoded string length.

---

# Exact distinction between source and value

For string scanning, keep these concepts separate:

```text
source lexeme
decoded value
source position
```

For example:

```ars
"a\tb"
```

Source inner text:

```text
a\tb
```

Decoded token value:

```text
a<TAB>b
```

Source cursor advancement:

```text
4 source characters inside the delimiters
```

Do not reconstruct source coordinates from decoded values.

---

# Recommended implementation shape

Extend the existing generalized string scanner.

Conceptually:

```text
consume opening delimiter

value = []

while not EOF:
    char = current

    if char == delimiter:
        consume delimiter
        return STRING(decoded value)

    if char is physical newline:
        error

    if char == "\":
        consume backslash

        if EOF or physical newline:
            error

        escaped = current

        decode using small explicit mapping

        consume escaped character
        append decoded value
        continue

    consume ordinary character
    append it
```

A small explicit escape mapping is appropriate:

```python
ESCAPES = {
    "\\": "\\",
    "'": "'",
    '"': '"',
    "n": "\n",
    "r": "\r",
    "t": "\t",
}
```

The exact location of this mapping may vary.

Do not make it public API unnecessarily.

---

# Do not delegate escape decoding to Python

Do NOT use approaches such as:

```python
bytes(...).decode("unicode_escape")
```

or:

```python
ast.literal_eval(...)
```

or Python source evaluation.

ARS owns its string semantics.

Escape decoding must be explicit and controlled by the ARS lexer.

This prevents Python-specific behavior from leaking into the language.

---

# Unknown escape example

Source:

```ars
"test\q"
```

must fail at the backslash/escape location.

Do not accept it simply because Python or another decoder might assign it some behavior.

---

# No Unicode escapes yet

Do NOT implement:

```text
\u0041
\U00000041
\x41
\N{...}
```

Unicode characters may still appear literally in a STRING if the existing source handling permits normal Unicode source text.

For example:

```ars
"Привет"
```

may remain ordinary literal characters.

But encoded escape notation is not part of this milestone.

---

# No null escape

Do NOT implement:

```text
\0
```

unless explicitly required by the current ARS specification.

Keep the initial escape language intentionally small.

---

# No octal escapes

Do NOT implement:

```text
\123
```

---

# No raw strings

Do NOT implement:

```text
r"hello\n"
r'...'
```

---

# No f-strings

Do NOT implement:

```ars
f"hello {name}"
f'hello {name}'
```

An `f` prefix remains outside this milestone.

---

# Tests

Add focused tests under:

```text
tests/lexer/
```

Prefer:

```text
tests/lexer/test_string_escapes.py
```

At minimum cover the following.

---

## Newline escape

Source:

```text
"line1\\nline2"
```

The resulting STRING value must equal Python test value:

```python
"line1\nline2"
```

---

## Tab escape

Source representing:

```ars
"key\tvalue"
```

must decode to a string containing an actual tab.

---

## Carriage return escape

Verify:

```text
\r
```

decodes correctly.

---

## Backslash escape

Source representing:

```ars
"\\"
```

must produce STRING value containing one backslash.

---

## Escaped double quote

Source representing:

```ars
"say \"hello\""
```

must produce:

```text
say "hello"
```

---

## Escaped single quote

Source representing:

```ars
'it\'s working'
```

must produce:

```text
it's working
```

---

## Escapes in opposite delimiter styles

Verify escape decoding remains shared for both:

```text
'...'
"..."
```

---

## Multiple escapes

Example:

```ars
"a\tb\nc\\d"
```

Verify the complete decoded value.

---

## Comment marker after decoded escape

Example:

```ars
"-- text\nnext"
```

must remain ONE STRING token.

No NEWLINE token is emitted for decoded `\n`.

---

## Physical newline still invalid

Source containing an actual newline inside a quoted string must still raise the unterminated-string error.

---

## Invalid escape

At minimum test:

```text
\q
\x
\u
```

Each must fail lexically.

Do not accidentally implement them.

---

## Invalid escape position

Verify the lexer error points to the source position of the invalid escape consistently.

---

## Trailing backslash

A string ending with a backslash before EOF must fail cleanly.

No raw Python exception may escape.

---

## Escape before physical LF

A backslash followed by an actual physical newline must not create line continuation.

It must fail.

---

## Escape before CRLF

Same behavior for CRLF.

---

## Source-position regression

Verify a token following a completed string with escapes has its correct SOURCE column.

Example conceptually:

```text
"a\nb" next
```

The next identifier position must be based on source characters:

```text
"a\nb"
```

not decoded string length.

This is an important regression test.

---

## Existing strings regression

All previous single/double quote tests must continue passing.

Especially verify:

```ars
'hello'
"hello"
'status = "healthy"'
"it's healthy"
''
""
```

remain unchanged.

---

## Existing lexer regression

Run the full test suite.

All previous milestones must remain green.

---

# Completion criteria

The task is complete when:

1. `\\` decodes correctly.
2. `\'` decodes correctly.
3. `\"` decodes correctly.
4. `\n` decodes correctly.
5. `\r` decodes correctly.
6. `\t` decodes correctly.
7. Escaped delimiters do not terminate strings.
8. Unknown escapes fail lexically.
9. Physical newlines remain forbidden inside basic strings.
10. Escape decoding does not emit NEWLINE tokens.
11. Source positions are based on source characters, not decoded values.
12. Single and double strings share escape semantics.
13. No Python escape-decoder shortcut is used.
14. No Unicode/hex/raw/f-string support was added.
15. Full test suite passes.
16. No next milestone was implemented.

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

`Lexer: punctuation and delimiters`

Do not implement it.
