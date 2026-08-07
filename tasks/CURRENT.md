# TASK 006 — Lexer: numeric literals

## Goal

Implement ARS numeric literals.

This milestone implements ONLY:

- integer literals;
- decimal floating-point literals.

Examples:

```ars
0
1
443
1000
3.14
0.5
92.5
```

Do NOT implement arithmetic operators, negative-number syntax, ranges, percentages, durations, hexadecimal notation, scientific notation, parser semantics, or runtime arithmetic yet.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant numeric literal sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all current lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Later versions may be consulted only to avoid architectural dead ends.

Do not implement later-version behavior.

---

# Existing lexer behavior

The lexer currently supports:

- source traversal;
- 1-based source positions;
- horizontal whitespace;
- LF;
- CRLF;
- NEWLINE;
- EOF;
- `--` comments;
- identifiers;
- keywords;
- `true`;
- `false`;
- `null`;
- constant identifiers using `#name`;
- temporary lexer errors for unsupported constructs.

Preserve all existing behavior.

---

# Token type

Numeric literals use the existing:

```text
TokenType.NUMBER
```

Do not create separate token types such as:

```text
INTEGER
FLOAT
DECIMAL
```

unless the current specification explicitly requires that change.

ARS currently uses one lexical NUMBER category.

---

# Integer literals

Examples:

```ars
0
1
10
443
1000
65535
```

must emit:

```text
NUMBER
```

with a Python integer as the token value.

Example:

```ars
443
```

must produce conceptually:

```python
Token(
    TokenType.NUMBER,
    443,
    line=1,
    column=1,
)
```

NOT:

```python
Token(
    TokenType.NUMBER,
    "443",
    ...
)
```

The lexer is allowed to convert syntactically valid numeric literal text into its primitive numeric value.

---

# Floating-point literals

ARS decimal floating-point literals use:

```text
digits "." digits
```

Examples:

```ars
3.14
0.5
92.5
100.001
```

must produce `NUMBER` with a Python float value.

Example:

```ars
3.14
```

conceptually:

```python
Token(
    TokenType.NUMBER,
    3.14,
    line=1,
    column=1,
)
```

---

# Required digits

For this milestone, a decimal literal MUST contain digits on both sides of the decimal point.

Valid:

```ars
0.5
1.0
92.5
```

Do NOT treat these as decimal literals:

```text
.5
1.
.
```

`.5` is intentionally not supported.

ARS should prefer:

```ars
0.5
```

This also avoids ambiguity with the language's future dot-based constructs.

Do not implement `DOT` tokenization merely to support invalid/trailing numeric input.

---

# Negative numbers

The minus sign is NOT part of a numeric literal.

Conceptually:

```ars
-10
```

will eventually become:

```text
MINUS
NUMBER(10)
```

and unary minus will be handled by the parser/interpreter.

Do NOT emit:

```text
NUMBER(-10)
```

from the lexer.

`MINUS` tokenization itself is outside this milestone.

Therefore `-10` may still fail at the unsupported `-` under the current lexer.

That is correct for this task.

---

# Scientific notation

Do NOT implement:

```text
1e3
1E3
1.5e4
2e-3
```

in this milestone unless the current ARS 0.0.1 specification explicitly requires it.

Do not invent scientific-notation semantics.

---

# Numeric separators

Do NOT implement numeric separators such as:

```text
1_000
10_000_000
```

unless explicitly required by the current specification.

The existing identifier handling of `_` must not be altered to accommodate this.

---

# Range interaction — CRITICAL

ARS later supports ranges such as:

```ars
1..1000
2..1000 by 2
```

The numeric scanner MUST NOT consume the first dot of `..` as a decimal point.

This task does NOT implement `RANGE`.

However, numeric scanning must already be compatible with it.

When scanning:

```text
1..1000
```

the first numeric token must be:

```text
NUMBER(1)
```

The scanner must stop BEFORE:

```text
..
```

The lexer may then raise the current unsupported-character error at the first `.` because RANGE is not implemented yet.

That is acceptable for this milestone.

What is NOT acceptable is interpreting the beginning as:

```text
NUMBER(1.0)
```

or consuming:

```text
1.
```

as one number.

---

# Decimal point decision

A `.` belongs to the current number ONLY when:

1. the scanner already consumed at least one digit;
2. the next character is `.`;
3. the character after that is a digit;
4. the next two characters are NOT `..`.

Conceptually:

```text
digits "." digits
```

is a float.

But:

```text
digits ".."
```

ends the number before the first dot.

---

# Multiple dots

Malformed sequences such as:

```text
1.2.3
```

must NOT be accepted as one NUMBER token.

The lexer may recognize:

```text
NUMBER(1.2)
```

and then fail on the unsupported second `.`.

Do not silently consume malformed numeric text.

---

# Leading zeroes

Unless the current ARS specification explicitly forbids them, lexical forms such as:

```ars
00
01
0005
00.5
```

may be accepted as decimal numeric literals.

Do not add semantic restrictions that are not part of the current task.

Their token values should still be ordinary numeric values.

If the specification explicitly defines a different rule, follow it and report it.

---

# Position tracking

NUMBER token position points to the FIRST digit.

Example:

```text
"   443"
```

must emit:

```text
NUMBER(443)
```

at:

```text
line 1
column 4
```

Example:

```text
"\n  3.14"
```

must produce:

```text
NEWLINE
NUMBER(3.14)
EOF
```

with the number beginning at:

```text
line 2
column 3
```

EOF location must remain correct.

---

# Comments interaction

Existing comments remain unchanged.

Example:

```text
"443 -- HTTPS\n"
```

must produce:

```text
NUMBER(443)
NEWLINE
EOF
```

Example:

```text
"3.14--comment"
```

must produce:

```text
NUMBER(3.14)
EOF
```

The comment begins after the number.

---

# Whitespace interaction

Example:

```text
"1 2 3"
```

must produce:

```text
NUMBER(1)
NUMBER(2)
NUMBER(3)
EOF
```

with correct positions.

---

# Newline interaction

Example:

```text
"10\n20\n3.5"
```

must produce:

```text
NUMBER(10)
NEWLINE
NUMBER(20)
NEWLINE
NUMBER(3.5)
EOF
```

with correct positions.

---

# Identifier interaction

Do NOT modify identifier rules.

A numeric scanner begins only when the current character is a decimal digit.

Do not allow digits to become identifier-start characters.

Existing:

```ars
node123
```

must remain:

```text
IDENT("node123")
```

because identifier scanning begins from `n` and consumes the later digits.

---

# Recommended implementation shape

A helper such as:

```python
def _consume_number(self) -> Token:
    ...
```

is appropriate.

Keep it simple.

Conceptually:

```text
consume integer digits

if next characters represent "." + digit
and NOT "..":
    consume "."
    consume fractional digits

convert:
    int if no decimal point
    float if decimal point exists
```

Do not use regular expressions if the existing lexer is cursor-based and a direct scanner is simpler.

Preserve the lexer architecture already established.

---

# Error handling

This task should not introduce a full diagnostic framework.

Continue using the existing lexer-level error mechanism for unsupported syntax.

Do not leak raw Python conversion exceptions such as:

```text
ValueError
IndexError
```

for valid numeric literals.

If an internal conversion could fail, handle it within the lexer abstraction.

---

# Explicitly out of scope

Do NOT implement:

- negative numeric literals;
- unary operators;
- PLUS;
- MINUS;
- arithmetic expressions;
- percentages;
- durations;
- hexadecimal;
- binary;
- octal;
- scientific notation;
- numeric separators;
- `.5`;
- `1.`;
- DOT tokenization;
- RANGE tokenization;
- `by`;
- parser;
- AST;
- validator;
- interpreter;
- runtime;
- arithmetic evaluation;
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

Prefer a dedicated file:

```text
tests/lexer/test_numbers.py
```

At minimum test the following.

---

## Zero

Source:

```text
"0"
```

Expected:

```text
NUMBER(0)
EOF
```

Assert:

```python
type(token.value) is int
```

---

## Positive integers

Test:

```text
"1"
"443"
"1000"
"65535"
```

Each must produce NUMBER with integer value.

---

## Float

Source:

```text
"3.14"
```

Expected:

```text
NUMBER(3.14)
EOF
```

Assert that the value is a float.

---

## Fraction below one

Source:

```text
"0.5"
```

Expected:

```text
NUMBER(0.5)
EOF
```

---

## Multiple numeric literals

Source:

```text
"1 443 3.14 0.5"
```

Expected:

```text
NUMBER(1)
NUMBER(443)
NUMBER(3.14)
NUMBER(0.5)
EOF
```

Verify token values and positions.

---

## Newlines

Source:

```text
"10\n20\n3.5"
```

Expected:

```text
NUMBER(10)
NEWLINE
NUMBER(20)
NEWLINE
NUMBER(3.5)
EOF
```

Verify locations.

---

## Leading whitespace

Source:

```text
"   443"
```

NUMBER must begin at:

```text
line 1
column 4
```

---

## Comments

Source:

```text
"443 -- HTTPS\n"
```

Expected:

```text
NUMBER(443)
NEWLINE
EOF
```

---

## Comment without whitespace

Source:

```text
"3.14--comment"
```

Expected:

```text
NUMBER(3.14)
EOF
```

---

## Integer versus float value

Explicitly verify:

```text
1
```

uses an `int` value.

And:

```text
1.0
```

uses a `float` value.

Do not collapse `1.0` to integer `1`.

---

## Range compatibility

This is an architectural regression test.

Source:

```text
"1..1000"
```

RANGE itself is NOT implemented yet.

The lexer is therefore allowed to raise `LexerError`.

However, verify by an appropriate focused test or internal behavior that number scanning stops after:

```text
1
```

and does NOT treat:

```text
1.
```

as a float.

Do not implement RANGE simply to make this source fully tokenize.

If testing a private helper would couple the tests too tightly to implementation, prefer testing the resulting error location.

For:

```text
1..1000
```

the unsupported character should be the first `.` at:

```text
line 1
column 2
```

This proves that the numeric scanner consumed only `1`.

---

## Leading-dot decimal unsupported

Source:

```text
".5"
```

must not become NUMBER.

Under the current milestone it should fail at:

```text
line 1
column 1
```

---

## Trailing-dot decimal unsupported

Source:

```text
"1."
```

must not be accepted as NUMBER(1.0).

The scanner should produce/consume the integer portion only and then encounter unsupported `.`.

Verify the lexer reports the unsupported dot at:

```text
line 1
column 2
```

---

## Malformed multiple dots

Source:

```text
"1.2.3"
```

must not become a single NUMBER.

It may consume:

```text
NUMBER(1.2)
```

before failing on the second dot.

Verify the failure position if consistent with the architecture.

---

## Existing identifier behavior

Ensure:

```text
"node123"
```

remains:

```text
IDENT("node123")
EOF
```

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

must continue to pass.

---

# Completion criteria

The task is complete when:

1. Integer literals work.
2. Decimal float literals work.
3. NUMBER values use int/float rather than numeric strings.
4. Source positions are correct.
5. `.5` is not accepted.
6. `1.` is not accepted as a float.
7. Negative-number semantics are not implemented.
8. Numeric scanning stops before future `..`.
9. Comments continue to work.
10. Identifiers continue to work.
11. All tests pass.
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

Only decisions already authorized by this task/specification.

## Ambiguities

Any language-design ambiguity discovered.

## Next milestone

`Lexer: duration and percentage literals`

Do not implement it.
