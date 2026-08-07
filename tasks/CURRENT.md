# TASK 003 — Lexer: line comments

## Goal

Implement ARS single-line comments.

ARS line comments begin with:

```ars
--
```

and continue until the next physical newline or EOF.

This task implements ONLY comment recognition and skipping.

Do not implement identifiers, numbers, strings, general operators, indentation, parser functionality, or runtime functionality.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant lexer/comment sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- existing lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement requirements from later language versions.

---

# Existing lexer behavior

The lexer currently supports:

- source traversal;
- 1-based line/column tracking;
- horizontal whitespace skipping;
- LF newlines;
- CRLF newlines;
- NEWLINE tokens;
- EOF;
- temporary `LexerError` for unsupported characters.

Preserve all existing behavior.

---

# Comment syntax

ARS comments use:

```ars
-- comment text
```

Everything after `--` until newline or EOF is ignored by the lexer.

Example:

```ars
-- hello
```

must produce:

```text
NEWLINE
EOF
```

The comment itself does NOT produce a token.

---

# Comment at EOF

Example:

```ars
-- hello
```

with no trailing newline must produce:

```text
EOF
```

The EOF position must still represent the position immediately after the final source character.

---

# Inline comments

Comments may appear after whitespace or, eventually, after ARS expressions.

For this milestone only whitespace/comment input needs to be lexable.

Example:

```text
"    -- comment\n"
```

must produce:

```text
NEWLINE
EOF
```

Do NOT implement identifiers or expressions merely to test inline comments after code.

Later, once identifiers exist:

```ars
value: 10 -- comment
```

will naturally work using the same comment logic.

---

# Empty comments

This is valid:

```ars
--
```

It represents an empty comment.

With a trailing newline:

```text
"--\n"
```

expected tokens:

```text
NEWLINE
EOF
```

Without a trailing newline:

```text
"--"
```

expected:

```text
EOF
```

---

# Comment content

The lexer must ignore arbitrary comment contents until newline.

Examples include:

```ars
-- hello world
-- 123 + 456
-- ??? ...
-- func if else
-- another -- marker
```

A second `--` inside an existing comment has no special meaning.

Everything remains part of the same comment.

---

# Newline ownership

IMPORTANT:

The comment scanner must NOT consume the newline as part of the comment.

The existing newline logic remains responsible for emitting:

```text
NEWLINE
```

Conceptually:

```text
scan "-- hello"
stop before "\n"
existing newline scanner emits NEWLINE
```

This avoids duplicating newline semantics.

---

# CRLF

Comments followed by CRLF must preserve existing CRLF behavior.

Example:

```text
"-- comment\r\n"
```

expected:

```text
NEWLINE
EOF
```

Exactly one NEWLINE must be emitted.

---

# Lexing priority

`--` must be recognized as a comment opener before `-` is eventually implemented as the subtraction/minus token.

Although `MINUS` lexing is NOT part of this task, design the comment recognition so that future longest-match behavior remains clear:

```text
"--" before "-"
```

Do not implement `MINUS` yet.

---

# Recommended internal shape

A helper such as:

```python
def _consume_comment(self) -> None:
    ...
```

is appropriate.

The exact name is not mandatory.

It should consume characters until:

```text
LF
CRLF
EOF
```

but leave the newline itself for existing newline handling.

Avoid unnecessary abstraction.

---

# Explicitly out of scope

Do NOT implement:

- `MINUS` tokenization;
- arithmetic operators;
- identifiers;
- keywords;
- constants;
- numbers;
- durations;
- percentages;
- strings;
- interpolated strings;
- punctuation;
- comparisons;
- ranges;
- `??`;
- INDENT;
- DEDENT;
- parser;
- AST;
- interpreter;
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

At minimum cover:

## Comment with newline

Source:

```text
"-- hello\n"
```

Expected:

```text
NEWLINE
EOF
```

---

## Comment without final newline

Source:

```text
"-- hello"
```

Expected:

```text
EOF
```

---

## Empty comment

Source:

```text
"--\n"
```

Expected:

```text
NEWLINE
EOF
```

---

## Empty comment at EOF

Source:

```text
"--"
```

Expected:

```text
EOF
```

---

## Leading whitespace

Source:

```text
"    -- hello\n"
```

Expected:

```text
NEWLINE
EOF
```

Verify the NEWLINE position.

---

## Multiple comments

Source:

```text
"-- first\n-- second\n"
```

Expected:

```text
NEWLINE
NEWLINE
EOF
```

Verify positions.

---

## Comment containing future syntax

Source containing:

```ars
-- func test() >= 20 ?? 1..100
```

must not raise an error.

The entire content is ignored.

---

## Embedded comment marker

Source:

```text
"-- first -- second\n"
```

must still produce exactly:

```text
NEWLINE
EOF
```

---

## CRLF comment

Source:

```text
"-- comment\r\n"
```

must produce exactly:

```text
NEWLINE
EOF
```

---

## Regression tests

Run the entire test suite.

All existing token and lexer-foundation tests must continue to pass.

---

# Completion criteria

The task is complete when:

1. `--` comments are recognized.
2. Comment contents are ignored.
3. Comments do not emit tokens.
4. Newlines after comments still emit NEWLINE.
5. Comments at EOF work.
6. CRLF behavior remains correct.
7. Position tracking remains correct.
8. Unsupported non-comment characters still raise `LexerError`.
9. Existing tests pass.
10. New comment tests pass.
11. No later lexer functionality was implemented.

---

# Completion response

Report:

## Implemented

What was added.

## Files changed

Exact files changed.

## Tests

Exact commands and result.

## Decisions

Only decisions authorized by the task/spec.

## Ambiguities

Any language-design ambiguity discovered.

## Next milestone

`Lexer: identifiers and keywords`

Do not implement it.
