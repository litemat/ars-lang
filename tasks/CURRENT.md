# TASK 014 — Lexer: complete integration and debug token output

## Goal

Complete and stabilize the ARS 0.0.1 lexer as an integrated subsystem.

This milestone adds NO new language syntax.

The purpose is to verify that all lexer functionality implemented in previous milestones works correctly together on realistic multi-line ARS programs.

The completed pipeline after this task is:

```text
ARS source
    ↓
Lexer
    ↓
list[Token]
```

This milestone may also add a small deterministic token-debug formatter useful for upcoming parser development.

Do NOT implement parser, AST, validation, interpretation, runtime semantics, f-strings, or any later language feature.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- lexer-related portions of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- the complete `tests/lexer/` suite

Current implementation target remains:

```text
ARS 0.0.1
```

Do not use ARS 0.0.2 or 0.0.3 as implementation requirements.

---

# Existing lexer functionality

The lexer should now support all of the following.

## Structural tokens

```text
NEWLINE
INDENT
DEDENT
EOF
```

## Identifiers

```text
IDENT
CONSTANT_IDENT
```

## Literals

```text
NUMBER
STRING
DURATION
PERCENTAGE

TRUE
FALSE
NULL
```

## Keywords

Including the existing ARS 0.0.1 keyword set:

```text
func
return
when

if
elif
else

for
in
by
loop
break
continue
collect

except

and
or
not
is
```

## Punctuation

```text
:
,
.

(
)
[
]
{
}
```

## Operators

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

## Comments

```text
-- line comment
```

## Strings

Both:

```ars
'single quoted'
"double quoted"
```

with the currently defined escape set.

## Indentation

Indentation-sensitive block structure using:

```text
INDENT
DEDENT
```

with space-based indentation and suppression inside grouping delimiters.

---

# Core requirement

Do NOT add missing-looking syntax simply because an integration program would be easier with it.

If a sample cannot be expressed using the current ARS 0.0.1 lexer subset, change the sample.

Do not extend the language.

This task is stabilization, not feature development.

---

# Integration program 1 — basic executable-shaped ARS

Add a realistic lexer integration test based on source similar to:

```ars
#limit: 10

func double(value):
    return value * 2

number: 5
result: double(number)

if result = limit:
    print("match")
else:
    print('different')
```

The lexer must tokenize the complete source without error.

Verify important token structure, including:

```text
CONSTANT_IDENT
COLON
NUMBER
NEWLINE

FUNC
IDENT
LPAREN
IDENT
RPAREN
COLON
NEWLINE
INDENT

RETURN
IDENT
STAR
NUMBER
NEWLINE
DEDENT
```

and the subsequent assignments and conditional block.

Do NOT parse this program.

---

# Integration program 2 — infrastructure-oriented ARS

Use a program that resembles the intended ARS domain.

Example:

```ars
#timeout: 3s

host: 'api.example.com'
ports: [22, 80, 443]
usage: 92.5%

if usage >= 90%:
    status: "critical"
else:
    status: "healthy"

selected: null ?? status
```

Verify correct interaction between:

```text
CONSTANT_IDENT
DURATION
STRING
LBRACKET / COMMA / RBRACKET
PERCENTAGE
GTE
INDENT / DEDENT
NULL
NULL_COALESCE
```

No runtime meaning is required.

---

# Integration program 3 — ranges and loops

Use:

```ars
for port in 1..10:
    print(port)

for port in 2..20 by 2:
    print(port)
```

Verify interaction between:

```text
FOR
IDENT
IN
NUMBER
RANGE
NUMBER
BY
COLON
NEWLINE
INDENT
DEDENT
```

Do NOT implement loop semantics.

---

# Integration program 4 — comments and blank lines

Use a source similar to:

```ars
-- configuration

#timeout: 5s

if true:
    -- comment inside block
    value: 10

    -- another comment
    value: value + 1

-- final comment
```

Verify:

- comments produce no comment tokens;
- blank lines do not damage indentation state;
- comment-only lines do not create indentation levels;
- final DEDENT occurs correctly;
- EOF is emitted exactly once.

---

# Integration program 5 — grouping and indentation suppression

Use:

```ars
ports: [
    22,
    80,
    443
]

print(
    "ports",
    ports
)

if true:
    print("ready")
```

Verify:

- indentation inside `[]` creates no INDENT/DEDENT;
- indentation inside `()` creates no INDENT/DEDENT;
- the real `if` block creates exactly one INDENT and one DEDENT;
- physical NEWLINE behavior remains unchanged.

---

# Integration program 6 — strings versus syntax

Use strings containing source-like syntax:

```ars
a: "-- not a comment"
b: "1..1000"
c: "value >= 90%"
d: "#constant"
e: "[1, 2, 3]"
f: "hello\nworld"
```

Verify every right-hand value is exactly one STRING token.

The decoded `\n` must exist inside STRING value and must NOT produce a lexer NEWLINE token.

---

# Integration program 7 — longest-match regression

Use:

```ars
a: 1..100
b: value >= 10
c: value <= 20
d: value != 15
e: value ?? null
f: 80 % 3
g: 80%
-- - .. >= <= != ?? %
```

Verify:

```text
RANGE
GTE
LTE
NE
NULL_COALESCE
MOD
PERCENTAGE
```

all remain distinct.

The final comment must emit none of the contained operator tokens.

---

# EOF invariants

Every successful call to:

```python
Lexer(source).tokenize()
```

must produce exactly one:

```text
EOF
```

and it must be the final token.

No token may appear after EOF.

Add an integration assertion for this invariant.

---

# Structural-token invariants

For successfully tokenized indentation-balanced source:

```text
number of INDENT == number of DEDENT
```

at EOF.

This is an integration invariant, not necessarily something the lexer needs to assert internally.

Test it.

Do not add parser-level block validation.

---

# Source-position invariants

Integration tests must verify representative token positions across:

- beginning of file;
- indentation;
- nested indentation;
- after strings with escapes;
- after multi-character operators;
- after blank lines;
- after CRLF.

Do not check every token position in every integration test if that makes tests unreadable.

Use targeted assertions for important boundaries.

---

# CRLF full-program regression

Take at least one multi-line integration program and convert its physical line endings to:

```text
\r\n
```

It must produce the same token types and values as the LF version.

Line/column positions should remain semantically equivalent.

Do not emit two NEWLINE tokens for one CRLF sequence.

---

# Determinism

Tokenization must be deterministic.

For a fixed source:

```python
Lexer(source).tokenize()
```

called multiple times using new Lexer instances must produce equivalent token sequences.

Add a simple regression test if useful.

Do not introduce hidden global lexer state.

---

# Lexer instance isolation

State such as:

```text
indent stack
cursor
line
column
group depth
```

must belong to a Lexer instance.

Tokenizing one source must not affect another Lexer instance.

A small regression test is appropriate.

---

# Unsupported syntax remains unsupported

Do not weaken error behavior just to make integration tests pass.

Examples that should remain unsupported unless already explicitly part of ARS 0.0.1:

```text
?
!
&&
||
```

and unsupported escape sequences.

Do not silently skip unknown characters.

---

# Error regression

Keep targeted tests proving errors still occur for cases such as:

- bare unsupported `?`;
- bare unsupported `!`;
- invalid string escape;
- unterminated string;
- invalid unmatched dedent;
- leading indentation tab.

Do not create a new general error framework in this milestone.

---

# No lexer-level grammar validation

The lexer must still accept tokenizable but syntactically nonsensical streams.

For example:

```ars
1 + * 2
```

can lex as:

```text
NUMBER
PLUS
STAR
NUMBER
EOF
```

Likewise:

```ars
if:
```

may lex successfully.

The parser will reject malformed syntax later.

Do not make the lexer a parser.

---

# Debug token output

Add a SMALL deterministic token formatting helper only if it can be done without introducing CLI or parser responsibilities.

A suitable API would be something conceptually equivalent to:

```python
def format_tokens(tokens: list[Token]) -> str:
    ...
```

The exact module/location should follow the current repository architecture.

A useful representation is one token per line, for example:

```text
1:1   IDENT           'value'
1:6   COLON           ':'
1:8   NUMBER          10
1:10  NEWLINE         '\n'
2:1   EOF             None
```

Exact spacing is not important.

The following ARE important:

- deterministic;
- human readable;
- token type visible;
- token value visible;
- line visible;
- column visible.

Do NOT add ANSI colors.

Do NOT add logging dependencies.

Do NOT build an interactive debugger.

Do NOT make formatting part of token semantics.

---

# Debug output and escaped values

Use a representation that makes invisible characters understandable.

For example Python-style `repr()` for debug display is acceptable:

```text
STRING  'hello\nworld'
```

rather than printing an actual newline inside the debug table.

This is debug formatting only.

Do not change `Token.value`.

---

# Debug formatter placement

Prefer a small focused location.

Acceptable approaches include:

```text
ars/lexer.py
```

if it remains very small,

or a dedicated module such as:

```text
ars/debug.py
```

if that produces cleaner separation.

Do not introduce several new modules for one formatter.

---

# Do NOT add CLI commands

Do NOT implement:

```text
ars lex
ars tokens
ars --dump-tokens
```

in this task.

CLI integration can happen later when parser/runtime execution exists.

This milestone only needs a reusable debug formatting primitive for developer tests/debugging.

---

# Test organization

Create integration-focused tests separately from narrow lexer unit tests.

Preferred location:

```text
tests/lexer/test_lexer_integration.py
```

If debug formatting is implemented, a small focused file such as:

```text
tests/lexer/test_token_debug.py
```

is acceptable.

Do not rewrite all existing tests into the integration file.

Existing narrow tests remain valuable.

---

# Avoid giant exact-token snapshots

Do not make every integration test compare a 100-line manually typed token list unless necessary.

Prefer readable assertions such as:

- token type sequence;
- selected token `(type, value)` pairs;
- counts of INDENT/DEDENT;
- selected positions;
- EOF invariant.

For one representative short source, a complete exact token sequence is appropriate.

For larger programs, use focused structural assertions.

---

# Token helper in tests

A small test-only helper such as:

```python
def types(tokens):
    return [token.type for token in tokens]
```

or:

```python
def pairs(tokens):
    return [(token.type, token.value) for token in tokens]
```

is appropriate.

Avoid introducing production abstractions solely for test convenience.

---

# No refactor for aesthetics

Do not perform broad lexer rewrites simply because all features are now present.

Refactor production code ONLY when required to:

- fix an integration bug;
- remove clear duplicated logic that causes incorrect behavior;
- add the small token debug formatter.

Preserve working architecture.

This task should stabilize, not reinvent, the lexer.

---

# Full regression suite

Run:

```text
python -m pytest
```

All previous lexer tests must remain green.

Do not delete narrow tests simply because equivalent integration tests exist.

---

# Optional code quality check

Review the completed lexer for obvious issues such as:

- duplicated character-class rules;
- duplicated token mappings;
- accidental mutable global state;
- raw Python exceptions escaping;
- unreachable scanner branches;
- lexer state persisting between instances.

Fix only clear local issues.

Do not perform unrelated architectural refactors.

---

# Explicitly out of scope

Do NOT implement:

- AST;
- parser;
- recursive descent parser;
- Pratt parser;
- expression precedence;
- statement grammar;
- block grammar validation;
- validator;
- interpreter;
- scopes;
- functions;
- runtime;
- WARN;
- `except` semantics;
- `when` semantics;
- networking;
- files;
- processes;
- concurrency;
- f-strings;
- interpolation;
- CLI execution;
- REPL.

No new ARS syntax should be introduced by this milestone.

---

# Completion criteria

The task is complete when:

1. realistic multi-line ARS programs tokenize successfully;
2. all existing lexer features work together;
3. comments and blank lines interact correctly with indentation;
4. grouping suppresses INDENT/DEDENT correctly;
5. longest-match operators remain correct;
6. literal/operator ambiguities remain correct;
7. strings isolate their contents from normal token scanning;
8. LF and CRLF behavior is consistent;
9. EOF appears exactly once and last;
10. successful indentation structures close all levels before EOF;
11. Lexer instances are deterministic and isolated;
12. existing lexer errors still behave correctly;
13. a small deterministic token debug formatter exists if cleanly appropriate;
14. no parser behavior was introduced;
15. no new language syntax was introduced;
16. the complete test suite passes.

---

# Completion response

Report:

## Implemented

Summarize integration coverage and any small stabilization fixes.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Integration coverage

Which realistic ARS programs/cases were tested.

## Decisions

Only decisions authorized by the current task/specification.

## Ambiguities

Any remaining lexer/specification ambiguity.

## Lexer status

Explicitly state whether:

```text
SOURCE → LEXER → TOKENS
```

can now be considered complete for the currently implemented ARS 0.0.1 lexical scope.

## Next milestone

`AST foundation`

Do not implement it.
