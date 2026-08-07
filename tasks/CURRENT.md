# TASK 023 — Parser: range expressions

## Goal

Implement ARS range expressions.

Supported syntax:

```ars
start..end
```

and:

```ars
start..end by step
```

Examples:

```ars
1..10
1..1000
2..1000 by 2
start..end
start + 1..end * 2
1..10 by -2
```

ARS ranges are language-level expressions.

This milestone implements syntax and AST representation only.

Do NOT generate values, iterate, validate step direction, perform bounds checks, or execute ranges.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- range/expression/precedence sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- current AST/expression tests

Current implementation target:

```text
ARS 0.0.1
```

Authoritative ARS semantics already establish inclusive ranges such as:

```ars
1..1000
2..1000 by 2
```

Parser representation must preserve the syntax necessary for the future interpreter.

If the authoritative specification explicitly conflicts with a precedence decision in this task, report the conflict instead of silently hiding it.

---

# Existing expression support

The parser currently supports:

```text
primary expressions
grouping

unary:
    +
    -
    not

arithmetic:
    * / %
    + -

comparisons:
    =
    !=
    <
    <=
    >
    >=
    is
    in

logical:
    and
    or

null coalescing:
    ??
```

Preserve all existing behavior.

---

# New AST node

Add:

```text
RangeExpression
```

deriving from:

```text
Expression
```

Conceptual fields:

```python
line: int
column: int

start: Expression
end: Expression
step: Expression | None
```

Example:

```ars
1..10
```

becomes conceptually:

```text
RangeExpression
├── start = NumberLiteral(1)
├── end   = NumberLiteral(10)
└── step  = None
```

Example:

```ars
2..1000 by 2
```

becomes:

```text
RangeExpression
├── start = NumberLiteral(2)
├── end   = NumberLiteral(1000)
└── step  = NumberLiteral(2)
```

---

# Do NOT store RANGE/BY tokens

RangeExpression must not store:

```text
TokenType.RANGE
TokenType.BY
Token
```

or parser state.

The AST node itself represents the ARS range construct.

---

# No inclusive flag

ARS 0.0.1 ranges are inclusive by language definition.

Do NOT add:

```python
inclusive: bool
```

to every RangeExpression.

That would encode a permanently constant property redundantly.

Future runtime code knows that ARS RangeExpression means an inclusive range.

---

# Step representation

When source omits `by`:

```ars
1..10
```

store:

```python
step=None
```

Do NOT synthesize:

```python
NumberLiteral(value=1)
```

inside the parser.

The source did not contain that literal.

The future runtime may interpret:

```text
step=None
```

as the language's default step.

Parser preserves syntax; runtime supplies runtime defaults.

---

# Source position

RangeExpression begins where its `start` expression begins.

Example:

```ars
1..10
```

RangeExpression begins at the `1`.

Example:

```ars
-10..10
```

RangeExpression begins at the unary minus.

Conceptually use:

```text
start.line
start.column
```

for the range node.

Do not use the `..` token position.

---

# AST immutability

Follow existing AST conventions.

If AST nodes are frozen dataclasses, RangeExpression must also be frozen/immutable.

No mutation or evaluation methods.

---

# No runtime semantics

Do NOT implement:

- Python `range`;
- list generation;
- iteration;
- inclusive endpoint calculation;
- ascending/descending inference;
- step application;
- zero-step rejection;
- negative-step validation;
- integer-only checks.

Those belong to validator/interpreter/runtime stages.

---

# Parser token support

Lexer already provides:

```text
TokenType.RANGE
```

for:

```text
..
```

and:

```text
TokenType.BY
```

for keyword:

```text
by
```

Do not modify lexer behavior.

---

# Precedence

Introduce RANGE between arithmetic and comparisons.

Effective precedence from tighter to looser becomes:

```text
unary

* / %

+ -

..

= != < <= > >= is in

and

or

??
```

This is important for useful ARS expressions.

---

# Arithmetic endpoints

Because arithmetic binds tighter than RANGE:

```ars
1 + offset..limit * 2
```

must parse as:

```text
RangeExpression
├── ADD
│   ├── 1
│   └── offset
└── MULTIPLY
    ├── limit
    └── 2
```

Do NOT parse this as arithmetic applied outside the range.

---

# RANGE before comparisons

Range binds tighter than comparison operators.

This enables:

```ars
port in 1..10
```

to parse as:

```text
IN
├── Identifier("port")
└── RangeExpression
    ├── 1
    └── 10
```

rather than:

```text
Range(
    IN(port, 1),
    10
)
```

This ordering is deliberate.

---

# Comparison after range

Example:

```ars
1..10 = allowed
```

may syntactically become:

```text
EQUAL
├── RangeExpression(1, 10)
└── Identifier("allowed")
```

Parser does no type checking.

---

# Logical/null-coalesce interaction

Because RANGE binds tighter than:

```text
comparisons
and
or
??
```

examples such as:

```ars
1..10 ?? fallback
```

must use the completed RangeExpression as the left side of NullCoalesceExpression.

Likewise:

```ars
value ?? 1..10
```

must allow a RangeExpression on the fallback side.

---

# Basic range parsing

When Pratt parsing has already produced the left/start expression and current token is:

```text
RANGE
```

the parser should:

1. consume `RANGE`;
2. parse the range end expression;
3. optionally consume `BY`;
4. if BY exists, parse the step expression;
5. construct RangeExpression.

Integrate this into the existing Pratt expression mechanism.

Do not create a completely separate top-level parser.

---

# Endpoint binding

The end expression must accept operators that bind more tightly than RANGE.

Example:

```ars
1..10 + 5
```

must mean:

```text
RangeExpression
├── 1
└── ADD
    ├── 10
    └── 5
```

Likewise:

```ars
1..10 * 2
```

must put MULTIPLY inside the endpoint.

---

# Comparison should remain outside endpoint

Example:

```ars
1..10 < limit
```

must parse as:

```text
LESS
├── RangeExpression(1, 10)
└── limit
```

NOT:

```text
RangeExpression
├── 1
└── LESS(10, limit)
```

This follows the declared precedence.

---

# `by` belongs only to RangeExpression

`BY` is not a general binary operator.

Do NOT add:

```text
BinaryOperator.BY
```

Do NOT give BY its own general Pratt binding power.

It is consumed only as optional syntax belonging to an already recognized range.

---

# Range with step

Source:

```ars
1..10 by 2
```

must produce:

```text
RangeExpression
├── start = 1
├── end   = 10
└── step  = 2
```

---

# Step may be an expression

Step is an Expression, not just a numeric literal.

These should parse syntactically:

```ars
1..10 by step
1..10 by -1
1..10 by 1 + offset
1..10 by 2 * multiplier
```

Parser performs no type validation.

---

# Step binding

Arithmetic should be allowed inside the step.

Example:

```ars
1..10 by 1 + 1
```

must produce an ADD expression as `step`.

Likewise:

```ars
1..10 by 2 * multiplier
```

must produce MULTIPLY as step.

---

# Lower-precedence operators remain outside the range

A step parse must not accidentally absorb comparison/logical/null-coalescing operators that occur after the complete range.

Example:

```ars
1..10 by 2 = expected
```

should parse conceptually as:

```text
EQUAL
├── RangeExpression
│   ├── start = 1
│   ├── end   = 10
│   └── step  = 2
└── expected
```

Likewise:

```ars
1..10 by 2 and ready
```

must allow AND outside the RangeExpression.

---

# Step source positions

The step node retains its own existing source position.

RangeExpression itself still starts at `start`.

No special step span information is needed.

---

# Inclusive semantics boundary

ARS ranges are inclusive.

For example, future runtime interpretation of:

```ars
1..3
```

will represent:

```text
1, 2, 3
```

rather than Python's half-open range behavior.

However TASK 023 does NOT implement that runtime behavior.

Do NOT call Python:

```python
range(...)
```

in Parser or AST.

Do not convert endpoint values.

---

# No Python range object

Do NOT store:

```python
range(...)
```

inside RangeExpression.

AST operands remain Expression nodes.

---

# Identifier endpoints

These must parse:

```ars
start..end
start..end by step
```

No symbol resolution occurs.

---

# Unary endpoints

These must compose with existing unary syntax:

```ars
-10..10
1..-10
1..10 by -1
```

Remember lexer comment semantics:

```ars
--10
```

is a comment and is not double unary minus.

Do not modify lexer.

---

# Grouped endpoints

Examples:

```ars
(1 + 2)..10
1..(10 + 2)
(1)..(10)
```

must work naturally through grouping.

Grouping remains syntax-only.

---

# Grouped range

Source:

```ars
(1..10)
```

must return RangeExpression directly.

No GroupingExpression.

---

# Range inside comparison

Example:

```ars
port in 1..65535
```

is a critical integration case.

Expected AST:

```text
BinaryExpression(IN)
├── Identifier("port")
└── RangeExpression
    ├── NumberLiteral(1)
    ├── NumberLiteral(65535)
    └── step=None
```

This is one reason RANGE binds more strongly than IN.

---

# Range inside equality

Example:

```ars
candidate = 1..10
```

IMPORTANT:

At expression level `=` means equality.

Therefore this parses syntactically as:

```text
EQUAL
├── candidate
└── RangeExpression(1, 10)
```

It is NOT assignment.

Assignment remains `:` statement syntax.

---

# Range with null coalescing

Examples:

```ars
1..10 ?? fallback
value ?? 1..10
```

must compose with the existing NullCoalesceExpression.

Because `??` has weaker precedence, the RangeExpression is completed first.

---

# Range with logical operators

Example:

```ars
port in 1..10 and ready
```

must parse:

```text
AND
├── IN
│   ├── port
│   └── Range(1, 10)
└── ready
```

---

# Missing start expression

Source:

```ars
..10
```

must fail when expression parsing encounters RANGE as an invalid prefix token.

RANGE has no prefix form.

Do not consume it as a valid expression start.

---

# Missing end expression

Source:

```ars
1..
```

must:

1. consume the RANGE token after valid start;
2. attempt to parse end;
3. encounter EOF;
4. raise ParserError.

Do not construct incomplete RangeExpression.

---

# NEWLINE before end

Physical source:

```ars
1..
10
```

must fail at NEWLINE.

Do not introduce implicit line continuation.

---

# Missing end before BY

Source:

```ars
1.. by 2
```

must fail while attempting to parse the endpoint at BY.

BY cannot begin an ordinary expression.

---

# Missing step

Source:

```ars
1..10 by
```

must raise ParserError at EOF.

Do not interpret missing step as default step.

The default applies only when `by` is completely absent.

---

# NEWLINE after BY

Physical source:

```ars
1..10 by
2
```

must fail at NEWLINE.

---

# Invalid step prefix

Source:

```ars
1..10 by * 2
```

must fail at STAR.

---

# Step zero is parser-valid

Source:

```ars
1..10 by 0
```

must parse syntactically.

Do NOT reject step zero in Parser.

Whether zero is semantically allowed belongs to validator/runtime.

---

# Fractional step is parser-valid

Source:

```ars
1..10 by 0.5
```

may parse syntactically.

Do not invent integer-only parser restrictions.

---

# Duration/percentage endpoints are syntactically possible

Parser may accept:

```ars
1s..10s
10%..90% by 5%
```

because Parser does not perform type validation.

Whether such ranges make semantic sense belongs later.

---

# Chained ranges

Do NOT invent Python-style or mathematical chained range semantics for:

```ars
1..2..3
```

ARS 0.0.1 defines a range as one start, one end, and optional step.

A RANGE used while another ungrouped RANGE expression has already been completed should not silently become a nested left-associative range.

Prefer to reject an ungrouped chained range with ParserError.

At minimum, it must NOT silently receive ordinary left-associative binary-operator semantics.

If the current parser architecture makes a clean non-associative implementation possible, implement it.

If the authoritative specification explicitly defines chaining, follow the specification and report the difference.

---

# No BinaryOperator.RANGE

Do NOT extend BinaryOperator with:

```text
RANGE
```

RangeExpression is a dedicated language node.

Like NullCoalesceExpression, its structure/semantics are sufficiently distinct from generic BinaryExpression.

---

# Range associativity

RANGE is conceptually NON-associative.

Valid:

```ars
1..10
```

Not implicitly meaningful:

```ars
1..2..3
```

Do not apply the existing left-associative arithmetic convention to RANGE.

---

# BY without range

Source:

```ars
1 by 2
```

must NOT become a binary expression.

Parsing the first expression may return NumberLiteral(1) with BY remaining current.

Full statement/program grammar will later determine that the remaining BY makes the overall syntax invalid.

Do not make BY a standalone infix operator.

---

# BY as expression start

Source:

```ars
by 2
```

must fail because BY cannot begin an expression.

---

# Range and calls/member access

Postfix expressions are still not implemented.

Do NOT add them to support sources like:

```ars
config.start..config.end
make_start()..make_end()
```

Use identifiers in current tests.

Postfix syntax is the next major expression layer.

---

# Existing arithmetic regression

These must remain unchanged:

```ars
1 + 2 * 3
(1 + 2) * 3
-2 * 4 + 1
```

---

# Comparison/logical regression

These remain unchanged:

```ars
a = b
a != b
a or b and c
ready and not failed
```

---

# Null-coalescing regression

These remain unchanged:

```ars
a ?? b ?? c
a or b ?? c
a ?? b or c
```

except that range operands are now available.

---

# Recommended Pratt integration

Keep using one expression parser.

A focused special branch in the infix loop is appropriate:

```text
if current token is RANGE and binding power permits:
    parse end
    optionally parse BY step
    construct RangeExpression
```

Exact implementation should fit the existing parser structure.

Do not rewrite the entire Pratt parser.

---

# Range binding power

Introduce one range precedence level satisfying:

```text
+ -  >  RANGE  >  comparisons/is/in
```

Exact integer binding-power values remain private.

Do not expose them in AST.

---

# Non-associative implementation

If the Pratt implementation uses `(left_bp, right_bp)`, do not assume those values alone necessarily prevent:

```ars
1..2..3
```

from becoming left-associated.

Add a small explicit check if necessary.

Keep it local to RANGE handling.

Do not build a general associativity framework just for this task.

---

# Tests

Add focused tests, preferably:

```text
tests/ast/test_range_expression.py
tests/parser/test_range_expressions.py
```

or equivalent existing organization.

Do not remove existing expression tests.

---

# AST tests

## Hierarchy

RangeExpression is:

```text
Expression
Node
```

---

## Fields without step

Construct:

```text
RangeExpression(start=..., end=..., step=None)
```

and verify all fields.

---

## Fields with step

Verify an Expression step is preserved.

---

## Position

RangeExpression starts at `start.line/start.column`.

---

## Equality

Equivalent range AST nodes compare equal under existing value semantics.

---

## Immutability

Preserve frozen AST behavior.

---

# Parser tests

## Basic numeric range

```ars
1..10
```

---

## Large range

```ars
1..1000
```

---

## Identifier range

```ars
start..end
```

---

## Range with step

```ars
2..1000 by 2
```

---

## Identifier step

```ars
start..end by step
```

---

## Unary endpoint

```ars
-10..10
```

---

## Unary end

```ars
1..-10
```

---

## Negative step

```ars
10..1 by -1
```

---

## Arithmetic start

```ars
1 + offset..10
```

start must be ADD.

---

## Arithmetic end

```ars
1..10 + offset
```

end must be ADD.

---

## Arithmetic both sides

```ars
1 + offset..limit * 2
```

verify exact shape.

---

## Arithmetic step

```ars
1..10 by 1 + 1
```

step must be ADD.

---

## Grouped range

```ars
(1..10)
```

must return RangeExpression directly.

---

## Grouped endpoint

```ars
1..(10 + 2)
```

---

## Membership in range

```ars
port in 1..65535
```

must have RangeExpression as RHS of BinaryExpression(IN).

---

## Range then comparison

```ars
1..10 < limit
```

must have RangeExpression as left operand of LESS.

---

## Range with logical expression

```ars
port in 1..10 and ready
```

must produce AND whose left child is IN whose RHS is RangeExpression.

---

## Range and null coalescing

```ars
1..10 ?? fallback
```

NullCoalesceExpression.left must be RangeExpression.

---

## Range as fallback

```ars
value ?? 1..10
```

NullCoalesceExpression.right must be RangeExpression.

---

## Step followed by comparison

```ars
1..10 by 2 = expected
```

the comparison must be outside the RangeExpression.

---

## Step followed by AND

```ars
1..10 by 2 and ready
```

AND must be outside the RangeExpression.

---

## No step synthesizing

For:

```ars
1..10
```

verify:

```text
step is None
```

not NumberLiteral(1).

---

## Step zero parser-valid

```ars
1..10 by 0
```

must parse.

---

## Fractional step parser-valid

```ars
1..10 by 0.5
```

must parse.

---

## Missing start

```ars
..10
```

must raise ParserError.

---

## Missing end

```ars
1..
```

must raise ParserError.

---

## Missing end before BY

```ars
1.. by 2
```

must raise ParserError.

---

## Missing step

```ars
1..10 by
```

must raise ParserError.

---

## Invalid step

```ars
1..10 by * 2
```

must raise ParserError.

---

## NEWLINE before end

Physical:

```ars
1..
10
```

must fail.

---

## NEWLINE after BY

Physical:

```ars
1..10 by
2
```

must fail.

---

## BY without range

```ars
1 by 2
```

must NOT become a RangeExpression or BinaryExpression.

The first expression may parse as NumberLiteral(1) and leave BY current.

---

## Chained range

```ars
1..2..3
```

must not silently become an ordinary left-associated nested range.

Prefer ParserError for an ungrouped chained range.

---

# Lexer → Parser → AST integration

Use the real Lexer for representative inputs:

```ars
1..10
2..1000 by 2
start..end
-10..10
1 + offset..limit * 2
1..10 by -1
port in 1..65535
port in 1..10 and ready
1..10 ?? fallback
value ?? 1..10
```

Verify complete:

```text
SOURCE
 ↓
LEXER
 ↓
RANGE / BY tokens
 ↓
PRATT PARSER
 ↓
RangeExpression
```

---

# Lexer regression

Confirm:

```ars
1..10
```

still lexes RANGE as one token.

Do not modify numeric scanning.

In particular:

```ars
1.5
```

remains NUMBER(float).

And:

```ars
1..5
```

remains:

```text
NUMBER RANGE NUMBER
```

---

# Existing full regression

Run:

```text
python -m pytest
```

All previous lexer, AST, cursor, primary, grouping, unary, arithmetic, comparison/logical, and null-coalescing tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- runtime range generation;
- Python range conversion;
- inclusive endpoint execution;
- iterator behavior;
- step validation;
- type checking;
- calls;
- member access;
- indexing;
- list literals;
- Program parsing;
- assignment statements;
- constant declarations;
- for statements;
- loop statements;
- blocks;
- functions;
- validator;
- interpreter;
- runtime.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. RangeExpression exists.
2. start/end/step are AST expressions.
3. omitted step is stored as None.
4. RANGE parses through the existing expression parser.
5. optional BY step parses.
6. arithmetic binds tighter than RANGE.
7. RANGE binds tighter than comparisons/is/in.
8. range composes with logical operators.
9. range composes with null coalescing.
10. `port in 1..10` parses with the range as the IN RHS.
11. unary expressions work in range fields.
12. Parser performs no runtime/type/step validation.
13. ranges remain inclusive as a language semantic but are not executed yet.
14. BY is not introduced as a generic BinaryOperator.
15. RANGE is not introduced as BinaryOperator.
16. malformed ranges raise ParserError.
17. ungrouped chained ranges do not silently receive ordinary left-associative semantics.
18. postfix expressions remain unimplemented.
19. statements remain unimplemented.
20. all existing tests remain green.
21. full project test suite passes.
22. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact RangeExpression and parser support added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## AST design

Confirm RangeExpression contains:

```text
start
end
step
```

and stores no TokenType/Token/Python range object.

## Precedence

Confirm effective current precedence:

```text
unary
* / %
+ -
..
= != < <= > >= is in
and
or
??
```

## Range semantics boundary

Confirm:

- parser does not generate values;
- parser does not validate range types;
- parser does not validate step;
- inclusive behavior is deferred to runtime.

## BY behavior

Confirm BY is syntax local to RangeExpression and is not a generic binary operator.

## Ambiguities

Report any conflict in ARS 0.0.1 regarding:

- RANGE precedence;
- range chaining;
- step grammar.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PRIMARY / GROUPING ✅
UNARY ✅
ARITHMETIC ✅
RANGES ✅
COMPARISONS ✅
LOGICAL ✅
NULL COALESCING ✅
POSTFIX EXPRESSIONS ❌
STATEMENTS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: postfix calls and member access`

Do not implement it.
