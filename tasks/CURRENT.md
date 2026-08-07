# TASK 021 — Parser: comparison and logical binary expressions

## Goal

Extend the ARS Pratt expression parser with comparison and logical binary operators.

Implement parsing for:

```ars id="i9y46n"
=
!=
<
<=
>
>=

is
in

and
or
```

Examples:

```ars id="ea8plm"
status = 200
status != 500
usage < 90%
usage <= 90%
latency > 500
latency >= 500

value is null
port in ports

ready and healthy
ready or fallback

usage >= 90% and ready
a = b or c != d
```

This milestone extends the existing `BinaryOperator` / `BinaryExpression` design.

Do NOT implement:

- `??` null coalescing;
- `..` ranges;
- calls;
- member access;
- indexing;
- statements;
- assignment semantics;
- Program parsing;
- evaluation;
- type checking.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- comparison/logical/expression/precedence sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- arithmetic-expression tests
- unary-expression tests
- grouping tests
- primary-expression tests

Current target remains:

```text id="lfpyiu"
ARS 0.0.1
```

Do not implement later-version behavior.

---

# Existing expression support

The parser currently supports:

```text id="ox7xkz"
primary expressions
grouping
unary + / - / not
binary arithmetic:
    + -
    * / %
```

The parser already has a real Pratt infix loop and arithmetic binding powers.

Preserve the existing arithmetic behavior.

---

# Extend BinaryOperator

Extend the existing ARS-owned:

```text id="17cj16"
BinaryOperator
```

Do NOT create separate production node classes such as:

```text id="5s22if"
ComparisonExpression
LogicalExpression
EqualityExpression
```

The existing:

```text id="tf0diu"
BinaryExpression
```

is sufficient.

Add operator members conceptually corresponding to:

```text id="q44jrs"
EQUAL
NOT_EQUAL

LESS
LESS_EQUAL
GREATER
GREATER_EQUAL

IS
IN

AND
OR
```

Exact enum member naming may follow the existing naming style.

Suggested representations:

```python id="6mwfva"
EQUAL = "="
NOT_EQUAL = "!="

LESS = "<"
LESS_EQUAL = "<="
GREATER = ">"
GREATER_EQUAL = ">="

IS = "is"
IN = "in"

AND = "and"
OR = "or"
```

Do not store TokenType values in AST.

---

# Token → AST operator mapping

Parser maps:

```text id="53equc"
EQ   → BinaryOperator.EQUAL
NE   → BinaryOperator.NOT_EQUAL

LT   → BinaryOperator.LESS
LTE  → BinaryOperator.LESS_EQUAL
GT   → BinaryOperator.GREATER
GTE  → BinaryOperator.GREATER_EQUAL

IS   → BinaryOperator.IS
IN   → BinaryOperator.IN

AND  → BinaryOperator.AND
OR   → BinaryOperator.OR
```

Keep TokenType translation inside Parser.

AST remains lexer-independent.

---

# IMPORTANT: `:` versus `=`

ARS intentionally distinguishes:

```ars id="33e8oy"
value: 10
```

from:

```ars id="nriw0c"
value = 10
```

At expression level:

```text id="e48ohn"
=
```

is equality comparison.

Therefore:

```ars id="8qtl3j"
value = 10
```

must parse as:

```text id="d03bde"
BinaryExpression(EQUAL)
├── Identifier("value")
└── NumberLiteral(10)
```

Do NOT interpret `=` as assignment.

Assignment uses COLON and will be implemented in the statement parser later.

---

# Precedence hierarchy

Preserve arithmetic precedence and add lower tiers.

Required ordering from tighter to looser:

```text id="d32emh"
prefix unary

* / %

+ -

= != < <= > >= is in

and

or
```

Therefore arithmetic binds before comparisons.

Example:

```ars id="wvb8ya"
a + 1 >= b * 2
```

must parse conceptually as:

```text id="691b3q"
GREATER_EQUAL
├── ADD
│   ├── a
│   └── 1
└── MULTIPLY
    ├── b
    └── 2
```

---

# Logical precedence

`and` binds tighter than `or`.

Therefore:

```ars id="0h4qj7"
a or b and c
```

must parse as:

```text id="es6hnq"
OR
├── a
└── AND
    ├── b
    └── c
```

NOT:

```text id="96i92z"
AND
├── OR
│   ├── a
│   └── b
└── c
```

---

# Comparison versus logical operators

Comparisons bind tighter than logical `and` / `or`.

Example:

```ars id="9df329"
usage >= 90% and ready
```

must parse as:

```text id="7r8jiu"
AND
├── GREATER_EQUAL
│   ├── usage
│   └── 90%
└── ready
```

Example:

```ars id="0lpgf7"
a = b or c != d
```

must parse as:

```text id="mg26hr"
OR
├── EQUAL
│   ├── a
│   └── b
└── NOT_EQUAL
    ├── c
    └── d
```

---

# Arithmetic inside comparisons

Example:

```ars id="uz7yo7"
a + b = c * d
```

must parse:

```text id="097gkv"
EQUAL
├── ADD
│   ├── a
│   └── b
└── MULTIPLY
    ├── c
    └── d
```

---

# Grouping still overrides precedence

Example:

```ars id="qop8hw"
(a = b or c = d) and ready
```

must use the existing grouping behavior to override normal precedence.

Parentheses remain syntax-only.

Do NOT add GroupingExpression.

---

# Comparison associativity

Unless the authoritative ARS 0.0.1 specification explicitly defines chained-comparison semantics, do NOT invent Python-style comparison chaining.

Treat comparison operators as ordinary left-associative binary operators in this milestone.

Thus:

```ars id="4r1w7w"
a < b < c
```

may structurally parse as:

```text id="04b4ut"
LESS
├── LESS
│   ├── a
│   └── b
└── c
```

This milestone does NOT assign special mathematical semantics to that tree.

If ARS 0.0.1 explicitly specifies chained comparisons, report the conflict instead of inventing a partial implementation.

---

# Logical associativity

`and` is left-associative.

Example:

```ars id="s7i5r1"
a and b and c
```

→

```text id="t71kpj"
AND
├── AND
│   ├── a
│   └── b
└── c
```

`or` is also left-associative.

---

# `is`

ARS already has:

```text id="y1pfpy"
TokenType.IS
```

Parse it as a binary comparison-style operator.

Example:

```ars id="hsvdl0"
value is null
```

→

```text id="ooxjuj"
IS
├── Identifier("value")
└── NullLiteral
```

Do NOT implement identity semantics.

Interpreter/validator will define what `is` means.

---

# `in`

ARS already has:

```text id="63zw2t"
TokenType.IN
```

Parse it as a comparison-level binary operator.

Example:

```ars id="sd2ewb"
port in ports
```

→

```text id="i72mqr"
IN
├── Identifier("port")
└── Identifier("ports")
```

Do not require the right operand to actually be a collection.

Parser performs no type checking.

---

# No compound `is not` operator

Do NOT add a dedicated operator such as:

```text id="t02ojw"
IS_NOT
```

unless the current ARS 0.0.1 specification explicitly defines it.

Likewise, do not create:

```text id="8xxf9n"
NOT_IN
```

for:

```text id="owuqxd"
not in
```

unless explicitly required.

If those constructs appear through composition of existing operators, do not claim they are dedicated language operators.

---

# Existing `not` behavior

`not` was implemented in TASK 019 as a prefix unary operator.

Do not redesign its precedence in this milestone unless the authoritative ARS 0.0.1 specification explicitly requires a different relationship.

In particular, avoid adding tests that invent undocumented semantics for ambiguous forms such as:

```ars id="blp71h"
not a = b
```

This task tests `not` regression only in already established forms such as:

```ars id="31vxtt"
not ready
not not ready
```

and in unambiguous grouped forms where needed:

```ars id="cg9su5"
not (a = b)
```

If the current specification explicitly defines the precedence of `not` relative to comparisons, follow it and report any required change to the existing prefix binding-power design.

---

# Logical operands are syntactic expressions

Parser does not type-check.

Therefore this may parse:

```ars id="mko37c"
10 and "hello"
```

even if later semantic validation rejects it.

Likewise:

```ars id="5s50z3"
3s < 80%
```

may parse syntactically.

Do not enforce operand types in Parser.

---

# Equality operands

These are syntactically valid expression trees:

```ars id="xw2fwi"
10 = 10
"hello" != "world"
null = value
3s = timeout
```

No evaluation occurs.

---

# Comparison operators inside strings

Existing lexer behavior remains.

Source:

```ars id="uk3r0c"
"a >= b and c"
```

is one StringLiteral.

Parser must not inspect string contents.

---

# Missing right operand

All newly implemented binary operators require a right expression.

Examples:

```ars id="1e0x6x"
a =
a !=
a <
a <=
a >
a >=
a and
a or
a is
a in
```

must fail with ParserError when the RHS is missing.

No incomplete BinaryExpression is returned.

---

# NEWLINE does not continue expression

Physical source:

```ars id="g7uvji"
a and
b
```

must fail when RHS parsing encounters NEWLINE.

Do not add implicit line continuation.

Same for comparisons.

---

# Invalid right-side token

Example:

```ars id="szpeth"
a = * b
```

must fail because STAR cannot begin a prefix expression.

No recovery is required.

---

# Prefix operators still work on RHS

Examples:

```ars id="q11h7r"
a = -1
ready and not failed
```

must parse using existing unary support.

For example:

```text id="l98y4l"
AND
├── ready
└── UnaryExpression(NOT)
    └── failed
```

---

# Arithmetic remains higher precedence

Example:

```ars id="986foj"
a = 1 + 2 * 3
```

must produce EQUAL whose RHS is the complete arithmetic tree.

---

# Mixed comparison and AND/OR

Source:

```ars id="hmgcku"
a = 1 and b != 2 or c >= 3
```

must structurally become:

```text id="fjm40e"
OR
├── AND
│   ├── EQUAL
│   │   ├── a
│   │   └── 1
│   └── NOT_EQUAL
│       ├── b
│       └── 2
└── GREATER_EQUAL
    ├── c
    └── 3
```

---

# Pratt binding powers

Extend the existing focused infix binding-power mapping.

Do not replace working arithmetic precedence logic unnecessarily.

Conceptually, if arithmetic currently resembles:

```text id="nrrymg"
* / %    high
+ -      medium
```

add lower tiers:

```text id="fsncld"
comparisons/is/in    lower
and                  lower again
or                   lowest of current operators
```

Exact numeric values remain private implementation details.

---

# Suggested relative binding-power example

A layout conceptually equivalent to:

```text id="1azkvk"
* / %                  50
+ -                    40
comparisons/is/in      30
and                    20
or                     10
```

is acceptable.

Do not change to these exact numbers if the existing parser already has another clean scale.

Only relative ordering matters.

---

# Left associativity convention

Reuse the existing Pratt convention from arithmetic expressions.

Do not implement a second associativity algorithm specifically for comparisons/logical operators.

The same `(left_bp, right_bp)` scheme should naturally support these operators.

---

# RANGE remains unsupported

Do NOT give:

```text id="wa768q"
RANGE
```

a binding power in this task.

Example:

```ars id="luszjy"
a = 1..10
```

under the current partial grammar may parse the expression available before RANGE and leave RANGE current rather than constructing RangeExpression.

Do not add range parsing early.

---

# NULL_COALESCE remains unsupported

Do NOT register:

```text id="a1v48f"
NULL_COALESCE
```

as an infix operator yet.

Example:

```ars id="t7k5ro"
value = fallback ?? null
```

must not gain `??` semantics during this task.

---

# Calls/member access remain unsupported

Do not implement postfix grammar.

Expressions such as:

```ars id="yshsj6"
response.code = 200
```

cannot yet be fully parsed because member access is not implemented.

Do not add member access just to make comparison examples more realistic.

Use ordinary identifiers in tests.

Likewise:

```ars id="m7txqw"
check() = true
```

must not gain call parsing.

---

# Statement assignment remains unsupported

Remember:

```ars id="9syo6l"
value: 10
```

contains COLON and belongs to future statement parsing.

TASK 021 only handles expression:

```ars id="leaej3"
value = 10
```

as equality.

Do not create Assignment AST nodes.

---

# Expression parser stopping behavior

If the current token after a completed expression is not an operator supported by the current Pratt table, stop and return the expression.

Example:

```ars id="7wb6as"
a = b ?? fallback
```

after parsing the currently supported comparison portion, NULL_COALESCE remains current.

This allows future milestones to extend the same Pratt loop incrementally.

---

# AST design requirements

`BinaryOperator` remains ARS-owned.

`BinaryExpression` remains passive data.

Do NOT:

- add `evaluate()`;
- add Python operator callables;
- add TokenType fields;
- store parser state;
- store lexer Token objects.

---

# Tests

Add focused tests, preferably:

```text id="xio1hp"
tests/parser/test_comparison_logical_expressions.py
```

Extend binary AST tests for the new BinaryOperator members if appropriate.

Do not replace arithmetic tests.

---

# Required comparison tests

## Equality

```ars id="b2214s"
a = b
```

Expected BinaryExpression(EQUAL).

---

## Not equal

```ars id="9rf8i3"
a != b
```

---

## Less

```ars id="g10cyv"
a < b
```

---

## Less or equal

```ars id="32tvdq"
a <= b
```

---

## Greater

```ars id="58hny5"
a > b
```

---

## Greater or equal

```ars id="5x9wcn"
a >= b
```

---

## IS

```ars id="pffjjq"
value is null
```

---

## IN

```ars id="bzg2oi"
port in ports
```

---

# Required logical tests

## AND

```ars id="fdrakt"
ready and healthy
```

---

## OR

```ars id="f34jl6"
ready or fallback
```

---

## AND precedence over OR

```ars id="8144v9"
a or b and c
```

Verify AND is nested on the right of OR.

---

## Left associativity AND

```ars id="vi8t7n"
a and b and c
```

---

## Left associativity OR

```ars id="2gw5rw"
a or b or c
```

---

# Arithmetic/comparison precedence tests

## Addition before equality

```ars id="mx5het"
a + 1 = b
```

EQUAL.left must be ADD.

---

## Multiplication on comparison RHS

```ars id="hylq63"
a >= b * 2
```

GTE.right must be MULTIPLY.

---

## Full arithmetic comparison

```ars id="rfawm7"
a + 1 >= b * 2
```

---

# Comparison/logical precedence tests

## Comparison before AND

```ars id="a7phs5"
usage >= 90% and ready
```

AND.left must be GTE.

---

## Comparisons before OR

```ars id="ei81xm"
a = b or c != d
```

---

## Mixed AND/OR/comparison

```ars id="8c3i03"
a = 1 and b != 2 or c >= 3
```

verify exact structural precedence.

---

# Grouping tests

## Group comparison

```ars id="mtgok7"
(a = b)
```

must return the comparison BinaryExpression directly.

No grouping AST node.

---

## Group changes logical precedence

```ars id="1nfbvn"
(a or b) and c
```

must make OR the left child of AND.

---

## Grouped comparison with arithmetic

```ars id="czgkku"
(a + 1 = b * 2) and ready
```

---

# Unary regression

Verify:

```ars id="jslqav"
not ready
```

still works.

Verify:

```ars id="qfoxf1"
ready and not failed
```

works through existing unary parsing.

Use grouping for any precedence-sensitive `not`/comparison combination unless the current spec explicitly defines otherwise.

Example:

```ars id="00m4fr"
not (a = b)
```

should work through grouping.

---

# Parser does no type checking

Verify a syntactically odd expression such as:

```ars id="lhensy"
10 and "hello"
```

can still construct an AST.

Do not reject based on operand types.

---

# Missing RHS tests

Test at least:

```text id="j0co14"
"a ="
"a and"
"a or"
"a in"
```

All must raise ParserError.

---

# NEWLINE RHS test

Physical source:

```ars id="7bts4p"
a and
b
```

must fail at NEWLINE.

---

# Invalid RHS prefix

```ars id="it3wxb"
a = * b
```

must fail.

---

# Range remains unsupported

Test a form where RANGE remains unconsumed after the expression supported so far.

Do not implement RangeExpression.

---

# NULL_COALESCE remains unsupported

Verify `??` remains unconsumed/not parsed by this milestone.

---

# Call/member regression

Verify no call/member parsing was introduced.

---

# Lexer → Parser → AST integration

Use the real Lexer for representative expressions:

```ars id="4v2cdx"
status = 200
usage >= 90%
ready and healthy
ready or fallback
value is null
port in ports
usage >= 90% and ready
a + 1 >= b * 2
a = 1 and b != 2 or c >= 3
```

Verify complete source → AST structure.

---

# `=` lexical regression

Use real Lexer to prove:

```ars id="bctfq6"
a = b
```

contains one EQ token and parses equality.

Do not introduce `==`.

---

# Full regression

Run:

```text id="j0i5zp"
python -m pytest
```

All lexer, AST, cursor, primary, grouping, unary, and arithmetic tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- `??`;
- RangeExpression;
- null-coalescing operator AST;
- call expressions;
- member expressions;
- index expressions;
- list literals;
- assignment statements;
- constant declarations;
- Program parsing;
- NEWLINE statement parsing;
- INDENT/DEDENT block parsing;
- functions;
- return;
- if;
- loops;
- collect;
- except;
- when;
- validator;
- interpreter;
- runtime evaluation;
- comparison evaluation;
- short-circuit evaluation.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. BinaryOperator contains comparison operators.
2. BinaryOperator contains IS/IN.
3. BinaryOperator contains AND/OR.
4. `=` parses as equality.
5. `!=`, `<`, `<=`, `>`, `>=` parse.
6. `is` and `in` parse.
7. `and` and `or` parse.
8. arithmetic binds tighter than comparisons.
9. comparisons bind tighter than AND/OR.
10. AND binds tighter than OR.
11. implemented operators use the existing Pratt mechanism.
12. BinaryExpression remains AST-owned and lexer-independent.
13. Parser performs no operand type checking.
14. grouping continues to override precedence.
15. unary functionality remains intact.
16. RANGE remains unimplemented.
17. NULL_COALESCE remains unimplemented.
18. postfix expressions remain unimplemented.
19. statements remain unimplemented.
20. full project suite passes.
21. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact comparison/logical BinaryOperator members and parser support.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Precedence

Briefly state the effective current precedence from arithmetic through OR.

## Associativity

State the associativity behavior implemented.

## AST design

Confirm existing BinaryExpression is reused and no TokenType/Python operator callable is stored in AST.

## Decisions

Only decisions authorized by the task.

## Ambiguities

Especially report whether ARS 0.0.1 explicitly defines:

- chained comparisons;
- `not` precedence relative to comparisons;
- `is not`;
- `not in`.

Do not silently invent missing semantics.

## Current pipeline

```text id="i4ftqs"
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PRIMARY / GROUPING ✅
UNARY ✅
ARITHMETIC BINARY ✅
COMPARISONS ✅
LOGICAL AND/OR ✅
RANGE ❌
NULL COALESCE ❌
POSTFIX EXPRESSIONS ❌
STATEMENTS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: null coalescing expression`

Do not implement it.
