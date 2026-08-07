# TASK 005 — Lexer: constant identifiers

## Goal

Implement lexical recognition of ARS constant identifiers.

ARS constants are declared using a leading `#`.

Example:

```ars
#timeout: 3s
#servers: ['a', 'b']
```

For this milestone, implement ONLY the lexical recognition of:

```text
#identifier
```

as:

```text
TokenType.CONSTANT_IDENT
```

Do not implement the following colon, value expressions, numbers, strings, lists, parser semantics, constant immutability, or runtime behavior yet.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant constant/identifier sections of `docs/specs/ARS_0.0.1.md`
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

# Existing behavior

The lexer currently supports:

- source traversal;
- source position tracking;
- horizontal whitespace;
- LF and CRLF;
- NEWLINE;
- EOF;
- `--` comments;
- ordinary identifiers;
- keywords;
- `true`;
- `false`;
- `null`;
- temporary lexer errors for unsupported input.

Preserve all existing behavior.

---

# Constant identifier syntax

A constant identifier starts with:

```text
#
```

followed immediately by a valid ARS identifier.

The identifier rules remain:

```text
[A-Za-z_][A-Za-z0-9_]*
```

Valid examples:

```ars
#timeout
#default_timeout
#servers
#node1
#_internal
#HTTP2
#_
```

Each must produce exactly ONE:

```text
CONSTANT_IDENT
```

token.

---

# Token value

The `#` is syntax and must NOT be part of the token value.

Example:

```ars
#timeout
```

must produce conceptually:

```python
Token(
    TokenType.CONSTANT_IDENT,
    "timeout",
    line=1,
    column=1,
)
```

NOT:

```python
Token(
    TokenType.CONSTANT_IDENT,
    "#timeout",
    ...
)
```

The source position of the token must point to the `#`.

---

# Why CONSTANT_IDENT is a single token

The existing ARS token model already defines:

```text
CONSTANT_IDENT
```

There is no standalone HASH token.

Therefore:

```ars
#timeout
```

is lexically represented as:

```text
CONSTANT_IDENT("timeout")
```

Do not introduce a new `HASH` token.

Do not modify this design during this task.

---

# Constants versus normal identifiers

These must remain distinct:

```ars
timeout
#timeout
```

Expected:

```text
IDENT("timeout")
CONSTANT_IDENT("timeout")
```

The leading `#` only affects the constant declaration token.

Later references to the constant will use the ordinary identifier name:

```ars
#timeout: 3s

print(timeout)
```

The second `timeout` will eventually lex as:

```text
IDENT("timeout")
```

Do not attempt to resolve constants lexically.

The lexer does not know symbol semantics.

---

# Keywords after

A name following `#` is a constant identifier name, NOT a keyword token.

Example:

```ars
#if
#true
#return
```

must lex as:

```text
CONSTANT_IDENT("if")
CONSTANT_IDENT("true")
CONSTANT_IDENT("return")
```

provided the current ARS 0.0.1 specification permits keyword-shaped constant names.

IMPORTANT:

If the current specification explicitly forbids reserved keywords as constant names, do not silently decide otherwise.

In that case, report the ambiguity/constraint rather than inventing validation semantics.

Prefer keeping lexical recognition separate from semantic validation.

The lexer should generally recognize the lexical shape; later validation may reject reserved names if required.

---

# Identifier continuation

Digits are permitted after the first identifier character.

Examples:

```ars
#node1
#http2
#server123
```

must each produce one CONSTANT_IDENT token.

---

# Invalid forms

A `#` not followed by a valid identifier start must NOT be silently accepted.

Examples:

```text
#
#1
#-
#?
```

must raise the current lexer-level error or a small specialized lexer error if this improves diagnostics without expanding scope.

Do not silently skip the `#`.

Do not emit an empty CONSTANT_IDENT.

Do not implement numbers just to support `#1`.

---

# Whitespace after

Whitespace is NOT allowed between `#` and the identifier.

Therefore:

```text
# timeout
```

must NOT be treated as:

```text
CONSTANT_IDENT("timeout")
```

The `#` must be directly attached to the name.

Until a broader diagnostic system exists, raising `LexerError` is acceptable.

---

# Comments interaction

Existing comments must continue working.

Example:

```ars
#timeout -- default timeout
```

must produce conceptually:

```text
CONSTANT_IDENT("timeout")
EOF
```

or:

```text
CONSTANT_IDENT("timeout")
NEWLINE
EOF
```

when a physical newline exists.

Example:

```ars
#timeout--comment
```

must recognize:

```text
CONSTANT_IDENT("timeout")
```

then begin the comment at `--`.

---

# Newline interaction

Example:

```text
"#timeout\n#servers"
```

must produce:

```text
CONSTANT_IDENT("timeout")
NEWLINE
CONSTANT_IDENT("servers")
EOF
```

with correct source positions.

---

# Position tracking

The token position is the location of `#`.

Example:

```text
"   #timeout"
```

must emit:

```text
CONSTANT_IDENT("timeout")
```

at:

```text
line 1
column 4
```

Example:

```text
"\n  #servers"
```

must emit:

```text
NEWLINE
CONSTANT_IDENT("servers")
EOF
```

with constant position:

```text
line 2
column 3
```

---

# Recommended implementation shape

A helper such as:

```python
def _consume_constant_identifier(self) -> Token:
    ...
```

is appropriate.

Reuse the existing identifier character rules where possible.

Do NOT duplicate identifier syntax logic unnecessarily.

For example, if the lexer already has:

```text
_is_identifier_start
_is_identifier_part
```

reuse them.

Avoid creating parallel incompatible identifier scanners.

---

# Lexing priority

When the current character is:

```text
#
```

the lexer should attempt to scan a constant identifier.

Conceptually:

```text
"#" + valid identifier
        ↓
CONSTANT_IDENT
```

No standalone `#` token exists.

---

# Explicitly out of scope

Do NOT implement:

- colon tokenization;
- assignment semantics;
- constant immutability;
- symbol tables;
- parser constant nodes;
- numbers;
- floats;
- durations;
- percentages;
- strings;
- lists;
- dictionaries;
- punctuation;
- arithmetic operators;
- comparison operators;
- ranges;
- `??`;
- `.flags`;
- member access;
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

Do not start the next milestone.

---

# Tests

Add focused tests under:

```text
tests/lexer/
```

Prefer a dedicated file such as:

```text
tests/lexer/test_constant_identifiers.py
```

At minimum cover the following.

---

## Basic constant

Source:

```text
"#timeout"
```

Expected:

```text
CONSTANT_IDENT("timeout")
EOF
```

---

## Leading whitespace

Source:

```text
"   #timeout"
```

Verify:

```text
CONSTANT_IDENT("timeout")
```

starts at:

```text
line 1
column 4
```

---

## Underscore

Sources:

```text
"#_private"
"#default_timeout"
"#_"
```

must form valid CONSTANT_IDENT tokens.

---

## Digits after first character

Sources:

```text
"#node1"
"#server123"
"#http2"
```

must form one CONSTANT_IDENT each.

---

## Multiple constants

Source:

```text
"#timeout #servers #host"
```

Expected:

```text
CONSTANT_IDENT("timeout")
CONSTANT_IDENT("servers")
CONSTANT_IDENT("host")
EOF
```

Verify token positions.

---

## Constant followed by newline

Source:

```text
"#timeout\n#servers"
```

Expected:

```text
CONSTANT_IDENT("timeout")
NEWLINE
CONSTANT_IDENT("servers")
EOF
```

Verify positions.

---

## Constant and normal identifier

Source:

```text
"#timeout timeout"
```

Expected:

```text
CONSTANT_IDENT("timeout")
IDENT("timeout")
EOF
```

---

## Comment after constant

Source:

```text
"#timeout -- comment\n"
```

Expected:

```text
CONSTANT_IDENT("timeout")
NEWLINE
EOF
```

---

## Comment without whitespace

Source:

```text
"#timeout--comment"
```

Expected:

```text
CONSTANT_IDENT("timeout")
EOF
```

---

## Invalid bare hash

Source:

```text
"#"
```

must raise lexer-level failure.

Do not emit:

```text
CONSTANT_IDENT("")
```

---

## Invalid numeric start

Source:

```text
"#123"
```

must not become a constant identifier.

Numeric literals are outside this milestone.

---

## Whitespace between # and identifier

Source:

```text
"# timeout"
```

must not become:

```text
CONSTANT_IDENT("timeout")
```

It should fail lexically under current behavior.

---

## Keyword-shaped name

Test at least:

```text
"#if"
"#true"
```

If the specification has no explicit lexical prohibition, they should remain lexical CONSTANT_IDENT values rather than becoming IF/TRUE tokens.

If the specification explicitly forbids them, report that fact and follow the documented rule.

Do not invent parser/validator behavior.

---

## Regression tests

Run the entire existing test suite.

All previous tests for:

- tokens;
- lexer foundation;
- comments;
- identifiers;
- keywords;

must continue to pass.

---

# Completion criteria

The task is complete when:

1. `#name` produces one CONSTANT_IDENT.
2. `#` is excluded from token value.
3. Token position points to `#`.
4. Identifier syntax is reused consistently.
5. Digits after the first character work.
6. Invalid bare `#` is rejected.
7. Whitespace after `#` is rejected.
8. Existing comments still work.
9. Existing identifiers/keywords still work.
10. No assignment/parser/runtime semantics were implemented.
11. Entire test suite passes.
12. No next milestone was implemented.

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

Only decisions already authorized.

## Ambiguities

Any language-design ambiguity found.

## Next milestone

`Lexer: numeric literals`

Do not implement it.
