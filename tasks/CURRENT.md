# TASK 002 — Lexer foundation: cursor, whitespace, NEWLINE and EOF

## Goal

Create the initial ARS lexer infrastructure.

This task implements ONLY:

- source traversal;
- cursor/source position tracking;
- horizontal whitespace handling;
- NEWLINE tokenization;
- EOF emission.

Do not implement identifiers, numbers, strings, comments, operators, keywords, indentation blocks, or any parser functionality yet.

---

## Required reading

Read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- the lexer-related section of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- existing lexer tests

Current implementation target remains ARS 0.0.1.

Later specifications may be consulted only to avoid architectural dead ends.

Do not implement later-version language features.

---

# Existing token model

Reuse:

`ars/tokens.py`

Do not duplicate token types.

The lexer must emit existing `Token` objects.

Token source coordinates are 1-based:

```text
first line   = 1
first column = 1
```

---

# Required implementation

Create:

```text
ars/lexer.py
```

Implement a `Lexer` capable of traversing an ARS source string.

Recommended public shape:

```python
lexer = Lexer(source)
tokens = lexer.tokenize()
```

The exact internal design may differ if there is a clear architectural reason.

---

# Source cursor

The lexer must track at minimum:

```text
current character/index
line
column
```

It should provide small internal helpers such as:

```text
peek
advance
emit
at_end
```

or equivalent abstractions.

Do not create unnecessary generic lexer frameworks.

---

# Horizontal whitespace

For this task, horizontal spaces and tabs outside meaningful tokens are skipped.

Example:

```ars

```

must not emit whitespace tokens.

IMPORTANT:

Do not implement indentation semantics yet.

Leading spaces must not emit `INDENT` or `DEDENT` in this task.

That is a later milestone.

The implementation must nevertheless preserve enough position information to implement indentation correctly later.

---

# NEWLINE

A physical source newline emits:

```text
TokenType.NEWLINE
```

Example source:

```text
\n
```

produces:

```text
NEWLINE
EOF
```

Example:

```text
\n\n
```

produces:

```text
NEWLINE
NEWLINE
EOF
```

Use sensible token values consistently.

For example:

```python
Token(
    TokenType.NEWLINE,
    "\n",
    line=1,
    column=1,
)
```

is acceptable.

---

# Line endings

Support at minimum:

```text
LF   \n
CRLF \r\n
```

A CRLF sequence must behave as ONE logical newline.

Do not emit two NEWLINE tokens for `\r\n`.

The next token after a newline starts on:

```text
line + 1
column = 1
```

---

# EOF

Every token stream must end with exactly one:

```text
TokenType.EOF
```

Even an empty file must produce:

```text
EOF
```

EOF must retain a sensible source position representing the location immediately after the final source character.

---

# Unknown characters

Do NOT implement general unknown-character diagnostics yet unless required by the existing architecture.

This task only needs to lex inputs consisting of whitespace/newlines.

If non-whitespace content is encountered, it is acceptable for the current lexer to raise a clearly named temporary lexer error such as:

```text
LexerError
```

or another minimal project-specific error.

Do not silently skip unknown characters.

Do not expose raw Python exceptions such as:

```text
IndexError
KeyError
```

to the caller.

---

# Explicitly out of scope

Do NOT implement:

- identifiers;
- keywords;
- constants beginning with `#`;
- numeric literals;
- duration literals;
- percentage literals;
- strings;
- interpolated strings;
- comments;
- punctuation;
- arithmetic operators;
- comparison operators;
- range `..`;
- null coalescing `??`;
- INDENT;
- DEDENT;
- parser;
- AST;
- interpreter;
- runtime;
- WARN;
- `except`;
- `when`;
- networking;
- concurrency.

Do not opportunistically start the next lexer milestone.

---

# Tests

Create/update tests under:

```text
tests/lexer/
```

At minimum test:

## Empty source

```text
""
```

Expected:

```text
EOF
```

---

## One newline

```text
"\n"
```

Expected:

```text
NEWLINE
EOF
```

---

## Multiple newlines

```text
"\n\n\n"
```

Expected:

```text
NEWLINE
NEWLINE
NEWLINE
EOF
```

---

## Horizontal whitespace only

Example:

```text
"    \t   "
```

Expected:

```text
EOF
```

---

## Whitespace around newline

Example:

```text
"   \n    "
```

Expected:

```text
NEWLINE
EOF
```

---

## CRLF

```text
"\r\n"
```

Expected:

```text
NEWLINE
EOF
```

Exactly one NEWLINE must be emitted.

---

## Position tracking

Verify line and column values.

At minimum prove that:

```text
NEWLINE at first physical newline
```

has the correct starting location and that EOF after a newline is located at:

```text
line 2
column 1
```

for:

```text
"\n"
```

---

## Existing tests

All existing token tests must continue to pass.

Run the entire test suite, not only the new lexer tests.

---

# Architectural constraints

The lexer must only perform lexical analysis.

It must NOT:

- understand variable semantics;
- build AST nodes;
- evaluate expressions;
- know about runtime scopes;
- execute ARS code.

Maintain the pipeline:

```text
source
  ↓
Lexer
  ↓
Tokens
```

Nothing beyond that belongs in this task.

---

# Completion criteria

The task is complete when:

1. `ars/lexer.py` exists.
2. Empty input emits exactly one EOF.
3. LF newlines emit NEWLINE.
4. CRLF emits one NEWLINE.
5. Horizontal whitespace is skipped.
6. Source positions are correct.
7. Unknown non-supported input is not silently discarded.
8. Existing tests still pass.
9. New tests pass.
10. No next-stage lexer features were implemented.

---

# Completion response

Report:

## Implemented

What was added.

## Files changed

Exact files.

## Tests

Exact commands and results.

## Decisions

Only decisions already permitted by this task/specification.

## Ambiguities

Any language-design ambiguity discovered.

## Next milestone

`Lexer: comments`

Do not implement that milestone.
