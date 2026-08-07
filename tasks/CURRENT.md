# TASK 007 — Lexer: duration and percentage literals

## Goal

Implement ARS duration and percentage literals.

This milestone implements ONLY lexical recognition of:

```ars
500ms
3s
5m
24h

80%
92.5%
```

using the existing token types:

```text
DURATION
PERCENTAGE
```

Do not implement runtime duration objects, percentage arithmetic, comparisons, parser semantics, operators, or resource thresholds.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant literal/lexer sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all existing lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement later-version runtime/resource behavior.

---

# Existing lexer behavior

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
- `#constant` identifiers;
- integer literals;
- decimal numeric literals;
- numeric/range compatibility.

Preserve all existing behavior.

---

# Duration syntax

The initial ARS duration suffixes are:

```text
ms
s
m
h
```

Meaning conceptually:

```text
ms = milliseconds
s  = seconds
m  = minutes
h  = hours
```

Examples:

```ars
500ms
250ms
1s
3s
5m
24h
```

Each complete duration literal emits ONE:

```text
TokenType.DURATION
```

token.

---

# Duration token value

For this lexer milestone, preserve the exact literal spelling as the token value.

Example:

```ars
500ms
```

must produce conceptually:

```python
Token(
    TokenType.DURATION,
    "500ms",
    line=1,
    column=1,
)
```

Do NOT yet convert it to:

```text
Duration(...)
500
timedelta(...)
```

Runtime representation belongs to a later milestone.

---

# Decimal durations

Durations may use the same decimal numeric syntax already supported by NUMBER.

Examples:

```ars
0.5s
1.5m
250.5ms
```

If the current ARS 0.0.1 specification does not explicitly forbid fractional durations, accept them lexically.

They must produce one DURATION token preserving source spelling.

Example:

```ars
0.5s
```

→

```text
DURATION("0.5s")
```

Do not introduce new decimal rules.

Reuse the numeric scanning rules already established.

---

# Duration matching priority

Duration detection must happen as part of numeric-literal recognition.

Conceptually:

```text
numeric component
      ↓
check immediate suffix
      ↓
ms / s / m / h
      ↓
DURATION
```

Example:

```ars
500ms
```

must NOT become:

```text
NUMBER(500)
IDENT("ms")
```

It must be:

```text
DURATION("500ms")
```

---

# Longest duration suffix

`ms` must be checked before `m` or `s`.

For:

```ars
500ms
```

the suffix is:

```text
ms
```

not:

```text
m
```

followed by:

```text
s
```

Use longest-match behavior.

---

# Duration token boundaries

A duration suffix must end at a lexical boundary.

Valid:

```text
500ms
500ms
500ms\n
500ms--comment
```

Do not partially recognize a duration inside a longer identifier-shaped suffix.

For example:

```text
500msx
```

must NOT become:

```text
DURATION("500ms")
IDENT("x")
```

simply because `ms` is a valid prefix.

Likewise:

```text
10seconds
```

must not be interpreted as `10s` followed by `econds`.

If the existing lexer naturally tokenizes these as NUMBER followed by IDENT, that is acceptable for this milestone unless the specification explicitly requires a lexical error.

Do not invent a new semantic validation layer.

The important requirement is that a DURATION token is emitted only when the suffix itself terminates cleanly.

---

# Percentage syntax

Percentages are numeric components immediately followed by:

```text
%
```

Examples:

```ars
0%
1%
80%
100%
92.5%
0.5%
```

Each complete percentage literal emits ONE:

```text
TokenType.PERCENTAGE
```

token.

---

# Percentage token value

Preserve exact source spelling.

Example:

```ars
92.5%
```

must produce:

```python
Token(
    TokenType.PERCENTAGE,
    "92.5%",
    line=1,
    column=1,
)
```

Do NOT convert it to:

```text
0.925
92.5
Percentage(...)
```

yet.

Percentage semantics belong to the runtime/parser stages.

---

# Numeric rules are reused

The numeric part of durations and percentages follows the NUMBER rules already implemented.

Therefore valid forms include:

```text
500ms
0.5s
80%
92.5%
```

but forms currently invalid as numbers remain invalid.

Do NOT newly support:

```text
.5s
1.s
.5%
1.%
```

If `.5` is unsupported as NUMBER, it remains unsupported here.

---

# Negative durations and percentages

Negative sign is not part of the literal.

Do NOT lex:

```text
-5s
-10%
```

as single duration/percentage tokens.

Unary minus remains parser territory.

Current lexer may still fail on `-`.

That is correct.

---

# Unknown duration units

Do NOT add units that are not defined for the current milestone.

Do not silently support:

```text
us
ns
d
w
mo
y
sec
min
hour
```

unless the current ARS 0.0.1 specification explicitly defines them.

Current required suffixes:

```text
ms
s
m
h
```

---

# Number versus duration

These must remain distinct:

```ars
500
500ms
```

Expected:

```text
NUMBER(500)
DURATION("500ms")
EOF
```

---

# Number versus percentage

These must remain distinct:

```ars
80
80%
```

Expected:

```text
NUMBER(80)
PERCENTAGE("80%")
EOF
```

---

# Duration versus identifier

Existing identifiers must remain unaffected.

Example:

```ars
ms
timeout
server5
```

remain ordinary identifiers.

A duration exists only when a valid numeric component is directly followed by a supported unit.

---

# Whitespace is not allowed inside literals

These are NOT single duration literals:

```text
500 ms
3 s
```

They may tokenize as:

```text
NUMBER
IDENT
```

because whitespace separates tokens.

Likewise:

```text
80 %
```

must not become one PERCENTAGE token.

`%` tokenization itself is not part of this milestone.

---

# Comments interaction

Existing comment handling must remain intact.

Example:

```text
"500ms--timeout\n"
```

Expected:

```text
DURATION("500ms")
NEWLINE
EOF
```

Example:

```text
"92.5% -- disk usage\n"
```

Expected:

```text
PERCENTAGE("92.5%")
NEWLINE
EOF
```

---

# Newline interaction

Source:

```text
"500ms\n3s\n80%\n92.5%"
```

must produce:

```text
DURATION("500ms")
NEWLINE
DURATION("3s")
NEWLINE
PERCENTAGE("80%")
NEWLINE
PERCENTAGE("92.5%")
EOF
```

with correct positions.

---

# Position tracking

Token position points to the first digit.

Example:

```text
"   500ms"
```

must emit DURATION at:

```text
line 1
column 4
```

Example:

```text
"\n  92.5%"
```

must emit PERCENTAGE at:

```text
line 2
column 3
```

EOF positions must remain correct.

---

# Range compatibility

Do not regress the existing rule for:

```ars
1..1000
```

The numeric scanner must still stop before `..`.

Duration/percentage support must not accidentally alter decimal/range handling.

Do NOT implement RANGE in this task.

---

# Recommended implementation shape

Prefer extending the existing numeric scanner rather than building a completely separate competing numeric parser.

A reasonable conceptual flow is:

```text
consume numeric component
        ↓
remember source lexeme
        ↓
if valid duration suffix follows:
    consume suffix
    return DURATION
        ↓
if '%' follows:
    consume %
    return PERCENTAGE
        ↓
otherwise:
    return NUMBER
```

Keep the lexer cursor-based.

Reuse existing numeric rules.

Avoid regex-based duplicate scanners if they would create two definitions of numeric syntax.

---

# Exact-source preservation

For DURATION and PERCENTAGE values, construct the token value from the exact consumed source slice where practical.

This ensures:

```text
500ms
0.5s
92.5%
```

retain their lexical representation.

Do not reconstruct them from converted float values because that may alter spelling.

For example:

```text
1.0s
```

must remain:

```text
"1.0s"
```

not:

```text
"1s"
```

---

# Explicitly out of scope

Do NOT implement:

- Duration runtime class;
- Percentage runtime class;
- duration arithmetic;
- percentage arithmetic;
- conversions;
- comparison semantics;
- threshold semantics;
- days/weeks/months;
- scientific notation;
- numeric separators;
- negative literals;
- arithmetic operators;
- `%` modulo operator;
- general punctuation;
- RANGE;
- DOT;
- strings;
- f-strings;
- lists;
- dictionaries;
- INDENT;
- DEDENT;
- parser;
- AST;
- validator;
- interpreter;
- runtime;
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
tests/lexer/test_duration_percentage_literals.py
```

or equivalent.

At minimum cover the following.

---

## Milliseconds

Source:

```text
"500ms"
```

Expected:

```text
DURATION("500ms")
EOF
```

---

## Seconds

Source:

```text
"3s"
```

Expected:

```text
DURATION("3s")
EOF
```

---

## Minutes

Source:

```text
"5m"
```

Expected:

```text
DURATION("5m")
EOF
```

---

## Hours

Source:

```text
"24h"
```

Expected:

```text
DURATION("24h")
EOF
```

---

## Longest suffix

Source:

```text
"500ms"
```

must produce exactly one DURATION.

It must not split the suffix.

---

## Fractional duration

Source:

```text
"0.5s"
```

Expected:

```text
DURATION("0.5s")
EOF
```

provided current specification does not forbid fractional durations.

---

## Integer percentage

Source:

```text
"80%"
```

Expected:

```text
PERCENTAGE("80%")
EOF
```

---

## Decimal percentage

Source:

```text
"92.5%"
```

Expected:

```text
PERCENTAGE("92.5%")
EOF
```

---

## Exact spelling

Verify:

```text
"1.0s"
```

keeps token value:

```text
"1.0s"
```

and:

```text
"80.0%"
```

keeps:

```text
"80.0%"
```

---

## Mixed literals

Source:

```text
"500 500ms 80 80%"
```

Expected:

```text
NUMBER(500)
DURATION("500ms")
NUMBER(80)
PERCENTAGE("80%")
EOF
```

Verify token positions.

---

## Multiple duration units

Source:

```text
"500ms 3s 5m 24h"
```

must emit four DURATION tokens.

---

## Comment interaction

Source:

```text
"500ms--comment\n92.5% -- disk\n"
```

Expected:

```text
DURATION
NEWLINE
PERCENTAGE
NEWLINE
EOF
```

---

## Newlines and positions

Source:

```text
"500ms\n  92.5%"
```

Verify:

```text
DURATION at line 1 column 1
NEWLINE at line 1 column 6
PERCENTAGE at line 2 column 3
```

and correct EOF.

---

## Unsupported leading-dot duration

Source:

```text
".5s"
```

must not become DURATION.

---

## Unsupported trailing-dot duration

Source:

```text
"1.s"
```

must not become DURATION.

---

## Unsupported leading-dot percentage

Source:

```text
".5%"
```

must not become PERCENTAGE.

---

## Unknown unit does not partially match

Source:

```text
"500msx"
```

must not produce:

```text
DURATION("500ms")
```

followed by IDENT("x").

Likewise:

```text
"10seconds"
```

must not produce DURATION("10s").

Follow existing tokenization/error behavior without adding semantic validation beyond this requirement.

---

## Existing identifiers remain identifiers

Sources:

```text
"ms"
"s"
"timeout"
```

remain identifiers where applicable.

Do not globally reserve duration suffixes as keywords.

---

## Range regression

Source:

```text
"1..1000"
```

must still stop numeric scanning at the first dot.

RANGE remains unimplemented.

Existing range-compatibility test must continue passing.

---

## Regression

Run the complete test suite.

All previous tests for:

- tokens;
- lexer foundation;
- comments;
- identifiers;
- keywords;
- constants;
- numbers;

must continue to pass.

---

# Completion criteria

The task is complete when:

1. `ms`, `s`, `m`, `h` duration literals work.
2. DURATION is one token.
3. `%` percentage literals work.
4. PERCENTAGE is one token.
5. Decimal numeric rules are reused.
6. Exact duration/percentage source spelling is retained.
7. Longest suffix matching handles `ms`.
8. Unknown longer suffixes are not partially recognized as durations.
9. Comments/newlines/positions remain correct.
10. Range compatibility remains intact.
11. No runtime semantics were implemented.
12. Entire test suite passes.
13. No next milestone was implemented.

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

`Lexer: string literals`

Do not implement it.
