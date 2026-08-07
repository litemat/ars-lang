# TASK 012 — Lexer: operators and longest-match tokenization

## Goal

Implement the initial ARS 0.0.1 operator set and formalize longest-match tokenization where operator prefixes overlap.

Implement lexical support for:

```text
+
-
*
/
%

=
!=
<
<=
>
>=

..
??
```

using the existing token types:

```text
PLUS
MINUS
STAR
SLASH
MOD

EQ
NE
LT
LTE
GT
GTE

RANGE
NULL_COALESCE
```

This task is lexical only.

Do NOT implement:

- operator precedence;
- unary semantics;
- arithmetic evaluation;
- comparison evaluation;
- ranges as runtime values;
- null-coalescing semantics;
- parser expressions;
- AST;
- interpreter behavior.

---

# Required reading

Before modifying code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- operator/expression/lexer sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all current lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not import later-version syntax unless explicitly present in the current specification.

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
- `#constant` identifiers;
- integer numbers;
- decimal numbers;
- durations;
- percentages;
- single-quoted strings;
- double-quoted strings;
- string escapes;
- punctuation and delimiters:
  - `:`
  - `,`
  - `.`
  - `(`
  - `)`
  - `[`
  - `]`
  - `{`
  - `}`

Preserve all existing behavior.

---

# Fundamental ARS distinction

ARS intentionally uses:

```ars
value: 10
```

for assignment/declaration syntax.

ARS uses:

```ars
value = 10
```

for equality comparison.

Therefore:

```text
:
```

remains:

```text
COLON
```

while:

```text
=
```

must emit:

```text
EQ
```

Do NOT introduce Python-style:

```text
==
```

for equality.

Do NOT change the existing meaning of `:`.

The lexer itself still does not implement assignment or comparison semantics.

---

# Arithmetic operators

Implement:

```text
+
-
*
/
%
```

as:

```text
PLUS
MINUS
STAR
SLASH
MOD
```

Token values preserve their source spelling.

Examples:

```python
Token(TokenType.PLUS, "+", ...)
Token(TokenType.MINUS, "-", ...)
Token(TokenType.STAR, "*", ...)
Token(TokenType.SLASH, "/", ...)
Token(TokenType.MOD, "%", ...)
```

---

# PLUS

Source:

```text
+
```

→

```text
PLUS("+")
```

No unary-plus semantics are implemented.

---

# MINUS

Source:

```text
-
```

→

```text
MINUS("-")
```

However, existing ARS comments start with:

```text
--
```

Therefore comment recognition has priority over MINUS tokenization.

This is critical.

Source:

```ars
-- comment
```

must remain a comment.

It must NOT become:

```text
MINUS
MINUS
IDENT
```

Source:

```text
- -
```

with separating whitespace must produce two MINUS tokens.

---

# STAR

Source:

```text
*
```

→

```text
STAR("*")
```

Do not implement exponentiation syntax such as:

```text
**
```

unless the current ARS 0.0.1 specification explicitly requires it.

If not specified, `**` may naturally become:

```text
STAR
STAR
```

Do not invent exponentiation.

---

# SLASH

Source:

```text
/
```

→

```text
SLASH("/")
```

ARS comments remain `--`.

Do NOT introduce:

```text
//
/*
*/
```

comment syntax unless explicitly required by the current specification.

Paths inside strings remain unaffected:

```ars
'/var/log/nginx/access.log'
```

is still one STRING token.

---

# MOD

Source:

```text
%
```

→

```text
MOD("%")
```

However, percentage literals already exist.

Therefore:

```ars
80%
```

must remain exactly:

```text
PERCENTAGE("80%")
```

NOT:

```text
NUMBER(80)
MOD("%")
```

But:

```ars
80 % 3
```

must produce:

```text
NUMBER(80)
MOD("%")
NUMBER(3)
```

This distinction depends on existing numeric literal scanning.

Do not break percentage literals.

---

# Equality comparison

Source:

```text
=
```

→

```text
EQ("=")
```

Examples:

```ars
status = 200
```

must tokenize as:

```text
IDENT("status")
EQ("=")
NUMBER(200)
EOF
```

Do NOT require `==`.

---

# Not-equal

Source:

```text
!=
```

→

```text
NE("!=")
```

This is one token.

Do NOT tokenize as two unrelated characters.

Standalone:

```text
!
```

is NOT part of the current required operator set.

Therefore a bare `!` should remain unsupported and raise the current lexer-level error.

Do not introduce a NOT_SYMBOL token.

ARS logical negation is currently represented by keyword:

```ars
not
```

---

# Less-than

Source:

```text
<
```

→

```text
LT("<")
```

---

# Less-than-or-equal

Source:

```text
<=
```

→

```text
LTE("<=")
```

This must be ONE token.

Longest-match requires testing `<=` before `<`.

---

# Greater-than

Source:

```text
>
```

→

```text
GT(">")
```

---

# Greater-than-or-equal

Source:

```text
>=
```

→

```text
GTE(">=")
```

This must be ONE token.

Longest-match requires testing `>=` before `>`.

---

# Range operator

ARS ranges use:

```text
..
```

Example:

```ars
1..1000
```

must now tokenize as:

```text
NUMBER(1)
RANGE("..")
NUMBER(1000)
EOF
```

This replaces the temporary previous behavior:

```text
NUMBER
DOT
DOT
NUMBER
```

The existing numeric scanner must still stop before `..`.

Do not implement range semantics yet.

---

# RANGE versus DOT

This distinction is critical.

Source:

```ars
response.data
```

must produce:

```text
IDENT("response")
DOT(".")
IDENT("data")
EOF
```

But:

```ars
1..1000
```

must produce:

```text
NUMBER(1)
RANGE("..")
NUMBER(1000)
EOF
```

Therefore:

```text
..
```

must be recognized before standalone:

```text
.
```

---

# Range syntax with `by`

`by` is already an ARS keyword.

Therefore:

```ars
2..1000 by 2
```

must now tokenize fully as:

```text
NUMBER(2)
RANGE("..")
NUMBER(1000)
BY("by")
NUMBER(2)
EOF
```

Do NOT implement range stepping semantics.

This task only makes the token stream possible.

---

# Decimal versus RANGE

Existing decimal behavior must remain intact.

These are different:

```ars
1.5
1..5
```

Expected:

```text
NUMBER(1.5)
```

versus:

```text
NUMBER(1)
RANGE("..")
NUMBER(5)
```

Do not modify the numeric scanner in a way that interprets:

```text
1..5
```

as:

```text
NUMBER(1.)
DOT
NUMBER(5)
```

or `NUMBER(1.0)`.

---

# NULL_COALESCE

ARS null coalescing uses:

```text
??
```

Example:

```ars
value ?? fallback
```

must produce:

```text
IDENT("value")
NULL_COALESCE("??")
IDENT("fallback")
EOF
```

Do not implement fallback evaluation.

---

# Bare question mark

A single:

```text
?
```

is not part of the required ARS 0.0.1 token set.

Therefore:

```text
?
```

must remain unsupported.

Do not silently emit a token for it.

Do not introduce QUESTION token.

---

# Longest-match principle

The lexer must follow longest-match behavior for overlapping operators.

At minimum:

```text
--  before -
..  before .
!=  as one token
<=  before <
>=  before >
??  as one token
```

Existing numeric percentage recognition must also remain higher priority than standalone `%` where appropriate:

```text
80% -> PERCENTAGE
```

---

# Important scanner priority

Conceptually, priority should preserve constructs approximately like:

```text
whitespace / physical newline

comments (`--`)

strings

constant identifiers

identifiers / keywords

numbers / durations / percentages

multi-character operators:
    !=
    <=
    >=
    ..
    ??

single-character operators:
    +
    -
    *
    /
    %
    =
    <
    >

single-character punctuation:
    :
    ,
    .
    (
    )
    [
    ]
    {
    }

unsupported input
```

The exact implementation structure may differ.

Do not reorder working scanners unnecessarily if equivalent semantics already exist.

---

# Prefer operator tables where sensible

A small mapping is appropriate.

For example conceptually:

```python
MULTI_CHAR_TOKENS = {
    "!=": TokenType.NE,
    "<=": TokenType.LTE,
    ">=": TokenType.GTE,
    "..": TokenType.RANGE,
    "??": TokenType.NULL_COALESCE,
}
```

and:

```python
SINGLE_CHAR_OPERATORS = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.MOD,
    "=": TokenType.EQ,
    "<": TokenType.LT,
    ">": TokenType.GT,
}
```

The exact naming/location is not mandatory.

Avoid over-engineering a generic lexer framework.

---

# Comment conflict

Comment recognition MUST continue to happen before MINUS recognition.

Tests must explicitly prove:

```ars
-- hello
```

still emits no MINUS tokens.

Likewise:

```ars
--- hello
```

should follow the existing comment rule:

the first `--` starts a comment, therefore the remaining `- hello` belongs to comment text.

Do not reinterpret it as MINUS followed by comment.

---

# Percentage conflict

Existing:

```ars
92.5%
```

must remain one:

```text
PERCENTAGE("92.5%")
```

But:

```ars
92.5 % 2
```

must tokenize:

```text
NUMBER(92.5)
MOD("%")
NUMBER(2)
EOF
```

---

# Operators inside strings

All operators inside strings remain ordinary string content.

Example:

```ars
"a >= b ?? c"
```

must remain exactly one:

```text
STRING("a >= b ?? c")
```

Likewise:

```ars
'1..1000'
```

remains STRING.

---

# Operators inside comments

Operators inside comments must be ignored.

Example:

```ars
-- x >= 10 ?? fallback 1..100
```

with newline produces only:

```text
NEWLINE
EOF
```

No operator tokens are emitted.

---

# No operator semantics in lexer

The lexer does NOT decide:

```text
binary versus unary
precedence
associativity
type checking
valid operand combinations
```

For example:

```ars
-10
```

may now tokenize as:

```text
MINUS("-")
NUMBER(10)
EOF
```

This does NOT mean negative-number semantics have been implemented.

The parser will later decide whether MINUS is unary or binary.

Likewise:

```ars
1 + * 2
```

is lexically valid as:

```text
NUMBER
PLUS
STAR
NUMBER
```

The lexer must not reject it for syntactic invalidity.

That is parser territory.

---

# No operator combinations beyond specified forms

Do not invent meaning for:

```text
==
===
&&
||
**
//
+=
-=
*=
/=
%=

=>
=<
<>
...
???
```

If individual characters are otherwise supported, some may naturally tokenize as multiple existing tokens.

That is acceptable.

Example:

```text
==
```

may become:

```text
EQ
EQ
```

Do not introduce `EQEQ`.

Whether the parser later rejects this is outside this task.

---

# Keyword logical operators remain keywords

Existing:

```text
and
or
not
is
in
```

remain keyword token types.

Do NOT introduce symbolic alternatives:

```text
&&
||
!
```

Logical syntax remains what the current token model/specification defines.

---

# Position tracking

Every operator token starts at the first source character of that operator.

Example:

```text
"  >="
```

must produce GTE at:

```text
line 1
column 3
```

Example:

```text
"1..10"
```

positions should be:

```text
NUMBER(1)      column 1
RANGE("..")    column 2
NUMBER(10)     column 4
EOF            column 6
```

Verify exact values according to existing 1-based cursor semantics.

---

# Operators across physical newlines

Multi-character operators may NOT span source lines.

For example:

```text
>
=
```

on two physical lines must be:

```text
GT
NEWLINE
EQ
```

not GTE.

Similarly:

```text
.
.
```

across a newline must not form RANGE.

Multi-character matching only considers adjacent source characters.

---

# CRLF regression

Existing CRLF normalization must remain unchanged.

Operators adjacent to CRLF must not affect newline handling.

---

# Examples that should now tokenize fully

## Arithmetic-shaped expression

```ars
result: a + b * 2
```

Expected categories:

```text
IDENT
COLON
IDENT
PLUS
IDENT
STAR
NUMBER
EOF
```

No precedence semantics yet.

---

## Comparison-shaped expression

```ars
status = 200
```

Expected:

```text
IDENT
EQ
NUMBER
EOF
```

---

## Compound comparison examples

```ars
latency >= 500
```

→ GTE

```ars
usage <= 80
```

→ LTE

```ars
status != 500
```

→ NE

---

## Range

```ars
ports: 1..1000
```

Expected:

```text
IDENT("ports")
COLON
NUMBER(1)
RANGE("..")
NUMBER(1000)
EOF
```

---

## Stepped range

```ars
ports: 2..1000 by 2
```

Expected:

```text
IDENT
COLON
NUMBER
RANGE
NUMBER
BY
NUMBER
EOF
```

---

## Null coalescing

```ars
value: response ?? null
```

Expected:

```text
IDENT
COLON
IDENT
NULL_COALESCE
NULL
EOF
```

---

# Explicitly out of scope

Do NOT implement:

- parser;
- Pratt parser;
- precedence;
- associativity;
- unary AST nodes;
- binary AST nodes;
- range AST nodes;
- null-coalescing AST nodes;
- arithmetic;
- comparison evaluation;
- runtime ranges;
- short-circuit semantics;
- assignment semantics;
- INDENT;
- DEDENT;
- validator;
- interpreter;
- WARN;
- networking;
- concurrency;
- f-strings.

Do not begin the next milestone.

---

# Tests

Add focused tests under:

```text
tests/lexer/
```

Prefer:

```text
tests/lexer/test_operators.py
```

At minimum cover the following.

---

## Single-character arithmetic operators

Source:

```text
"+ - * / %"
```

Expected:

```text
PLUS
MINUS
STAR
SLASH
MOD
EOF
```

Verify token values and positions.

---

## Comparison operators

Source:

```text
"= != < <= > >="
```

Expected:

```text
EQ
NE
LT
LTE
GT
GTE
EOF
```

Verify longest-match behavior.

---

## Range

Source:

```text
"1..1000"
```

Expected exactly:

```text
NUMBER(1)
RANGE("..")
NUMBER(1000)
EOF
```

The former DOT/DOT temporary behavior must disappear.

---

## Stepped range

Source:

```text
"2..1000 by 2"
```

Expected:

```text
NUMBER
RANGE
NUMBER
BY
NUMBER
EOF
```

---

## Decimal versus range

Source:

```text
"1.5 1..5"
```

Expected:

```text
NUMBER(1.5)
NUMBER(1)
RANGE
NUMBER(5)
EOF
```

---

## DOT versus RANGE

Source:

```text
"response.data 1..5"
```

must distinguish DOT and RANGE correctly.

---

## Null coalescing

Source:

```text
"value ?? fallback"
```

Expected:

```text
IDENT
NULL_COALESCE
IDENT
EOF
```

---

## Bare question mark

Source:

```text
"?"
```

must raise the current lexer-level error.

---

## Not-equal versus bare bang

```text
"!="
```

works.

```text
"!"
```

must remain unsupported.

---

## Comment priority over MINUS

Source:

```text
"-- comment\n- 1"
```

Expected:

```text
NEWLINE
MINUS
NUMBER(1)
EOF
```

There must be no MINUS tokens from the comment opener.

---

## Triple minus/comment behavior

Source:

```text
"--- comment\n"
```

must follow existing comment semantics and produce:

```text
NEWLINE
EOF
```

because the initial `--` begins a comment.

---

## Minus operators separated

Source:

```text
"- -"
```

Expected:

```text
MINUS
MINUS
EOF
```

---

## Percentage versus modulo

Source:

```text
"80% 80 % 3"
```

Expected:

```text
PERCENTAGE("80%")
NUMBER(80)
MOD("%")
NUMBER(3)
EOF
```

---

## Decimal percentage regression

Source:

```text
"92.5%"
```

must remain:

```text
PERCENTAGE("92.5%")
EOF
```

---

## Equality style

Source:

```text
"value = 10"
```

must produce EQ.

Do not require `==`.

---

## Colon remains separate

Source:

```text
"value: 10"
```

must still produce:

```text
IDENT
COLON
NUMBER
EOF
```

This verifies assignment syntax remains lexically distinct from equality comparison.

---

## Arithmetic-shaped source

Source:

```text
"result: a + b * 2"
```

must tokenize fully.

---

## Operators inside strings

Source:

```text
"\"a >= b ?? 1..10\""
```

must emit exactly one STRING and EOF.

---

## Operators inside comments

Source containing:

```text
-- >= <= != ?? .. + - * / %
```

must not emit operator tokens.

---

## Multi-character operator positions

Verify exact start positions for:

```text
!=
<=
>=
..
??
```

---

## Operators do not cross newline

Test at least:

```text
">\n="
```

Expected:

```text
GT
NEWLINE
EQ
EOF
```

and:

```text
".\n."
```

Expected:

```text
DOT
NEWLINE
DOT
EOF
```

---

## Unsupported symbolic logical operators

Do not add support for `&&` or `||`.

If these currently fail lexically, preserve that behavior.

---

## Existing keyword operators

Ensure:

```text
"and or not is in"
```

continue to emit their existing keyword token types.

---

## Regression

Run the entire test suite.

All previous lexer milestones must remain green.

---

# Completion criteria

The task is complete when:

1. PLUS works.
2. MINUS works.
3. STAR works.
4. SLASH works.
5. MOD works.
6. EQ works with single `=`.
7. NE works.
8. LT/LTE work.
9. GT/GTE work.
10. RANGE `..` works.
11. NULL_COALESCE `??` works.
12. longest-match behavior is correct.
13. `--` remains comment syntax.
14. `%` still participates in percentage literals where appropriate.
15. DOT and RANGE remain distinct.
16. decimal numbers remain correct.
17. operator token values/positions are correct.
18. no parser/operator semantics were implemented.
19. full test suite passes.
20. no next milestone was implemented.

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

Only decisions authorized by the task/specification.

## Ambiguities

Any language-design ambiguity found.

## Next milestone

`Lexer: INDENT and DEDENT`

Do not implement it.
