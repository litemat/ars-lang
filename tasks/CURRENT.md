# TASK 022 — Parser: null coalescing expression

## Goal

Implement the ARS null-coalescing expression:

```ars
left ?? fallback
```

Examples:

```ars
value ?? fallback
value ?? null
timeout ?? 3s
false ?? true
a ?? b ?? c
```

This milestone implements:

- `NullCoalesceExpression` AST node;
- parser support for `TokenType.NULL_COALESCE`;
- right associativity;
- precedence below logical `or`;
- composition with all currently implemented expressions.

Do NOT implement runtime null-coalescing behavior yet.

Do NOT implement ranges, calls, member access, indexing, statements, Program parsing, validator behavior, or interpreter evaluation.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- null/null-coalescing/expression/precedence sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- current Pratt/expression tests
- current AST tests

Current implementation target remains:

```text
ARS 0.0.1
```

If the authoritative ARS 0.0.1 specification explicitly defines a different precedence or associativity for `??`, report that conflict instead of silently implementing contradictory semantics.

Otherwise the semantics authorized by this task are:

```text
associativity: right
precedence: weaker than `or`
```

---

# Existing expression hierarchy

The parser currently supports:

```text
primary expressions
grouping

unary:
    +
    -
    not

binary arithmetic:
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
```

Preserve all existing expression behavior.

---

# Existing effective precedence

Before this task, precedence from tighter to looser is:

```text
unary

* / %

+ -

= != < <= > >= is in

and

or
```

TASK 022 adds a new lowest-precedence layer:

```text
unary

* / %

+ -

= != < <= > >= is in

and

or

??
```

Therefore `??` binds more weakly than every currently implemented infix operator.

---

# Why use a dedicated AST node

Add:

```text
NullCoalesceExpression
```

rather than extending:

```text
BinaryOperator
```

with a generic NULL_COALESCE member.

ARS `??` has special language semantics.

Future runtime behavior is:

```text
use the right expression only when the left result is null
```

It is NOT ordinary arithmetic/comparison binary evaluation.

It must not later become equivalent to boolean:

```text
or
```

In particular, future semantics must distinguish:

```text
null
```

from:

```text
false
0
""
```

Although runtime evaluation is NOT implemented in this task, representing `??` as its own AST node keeps that distinction explicit.

---

# New AST node

Add:

```text
NullCoalesceExpression
```

deriving from:

```text
Expression
```

Conceptual fields:

```python
line: int
column: int
left: Expression
right: Expression
```

Example:

```ars
value ?? fallback
```

becomes:

```text
NullCoalesceExpression
├── Identifier("value")
└── Identifier("fallback")
```

---

# No operator field required

Because the node itself represents one specific language operation, it does not need:

```text
operator
```

or:

```text
TokenType.NULL_COALESCE
```

inside the AST.

Do NOT store:

```python
TokenType.NULL_COALESCE
```

Do NOT store the lexer Token.

Do NOT store Python functions.

The AST node type itself carries the syntactic meaning.

---

# Source position

`NullCoalesceExpression` begins where its LEFT expression begins.

Example:

```ars
value ?? fallback
```

if `value` begins at:

```text
line 1
column 1
```

then the NullCoalesceExpression also begins at:

```text
line 1
column 1
```

Example:

```ars
-1 ?? fallback
```

the whole expression starts at the unary minus.

Use:

```text
left.line
left.column
```

for the new node.

Do not use the `??` token position as the expression start.

---

# AST immutability

Follow the existing AST conventions.

If AST nodes are immutable/frozen dataclasses:

```text
NullCoalesceExpression
```

must follow the same pattern.

Do not introduce mutation APIs.

---

# No evaluation

Do NOT implement behavior such as:

```text
null ?? 10 -> 10
false ?? 10 -> false
```

yet.

Those are future interpreter semantics.

Parser only constructs syntax.

---

# Parser token

The lexer already emits:

```text
TokenType.NULL_COALESCE
```

for:

```text
??
```

Do not modify lexer syntax.

Do not add a new token type.

---

# Pratt integration

Extend the existing Pratt infix loop so that:

```text
NULL_COALESCE
```

is recognized as an infix expression operator.

However, it does NOT construct BinaryExpression.

Instead it constructs:

```text
NullCoalesceExpression
```

Conceptually:

```text
parse left expression
        ↓
current == NULL_COALESCE
        ↓
binding power allows operator
        ↓
consume ??
        ↓
parse right expression
        ↓
NullCoalesceExpression(left, right)
```

Reuse the existing Pratt mechanism.

Do not create a second completely separate expression parser just for `??`.

---

# Precedence

`??` is weaker than logical `or`.

Required current hierarchy:

```text
unary                    strongest

* / %

+ -

comparisons / is / in

and

or

??                       weakest
```

---

# Example: OR before coalescing

Source:

```ars
a or b ?? c
```

must parse as:

```text
NullCoalesceExpression
├── OR
│   ├── a
│   └── b
└── c
```

Equivalent grouping:

```ars
(a or b) ?? c
```

---

# Example: OR on fallback side

Source:

```ars
a ?? b or c
```

must parse as:

```text
NullCoalesceExpression
├── a
└── OR
    ├── b
    └── c
```

Equivalent grouping:

```ars
a ?? (b or c)
```

---

# Arithmetic interaction

Source:

```ars
a + 1 ?? b * 2
```

must parse:

```text
NullCoalesceExpression
├── ADD
│   ├── a
│   └── 1
└── MULTIPLY
    ├── b
    └── 2
```

---

# Comparison interaction

Source:

```ars
a = b ?? c != d
```

under the authorized precedence must parse as:

```text
NullCoalesceExpression
├── EQUAL
│   ├── a
│   └── b
└── NOT_EQUAL
    ├── c
    └── d
```

because comparisons bind more tightly than `??`.

Do not reinterpret `=` as assignment.

---

# AND / OR interaction

Example:

```ars
a and b or c ?? fallback
```

must first build the logical expression according to existing precedence:

```text
OR
├── AND
│   ├── a
│   └── b
└── c
```

and then use that result as the left side of coalescing.

---

# Right associativity

`??` is RIGHT-associative.

Therefore:

```ars
a ?? b ?? c
```

must parse as:

```text
NullCoalesceExpression
├── a
└── NullCoalesceExpression
    ├── b
    └── c
```

NOT:

```text
NullCoalesceExpression
├── NullCoalesceExpression
│   ├── a
│   └── b
└── c
```

This distinction must be tested explicitly.

---

# Pratt right-associative binding

Use the existing Pratt binding-power convention.

Configure `??` so that an operator of the same precedence remains eligible while parsing its RIGHT operand.

Depending on the current Pratt implementation, this may mean conceptually something such as:

```text
left_bp = precedence
right_bp = precedence
```

rather than the left-associative pattern currently used for arithmetic/comparison/logical operators.

Follow the parser's existing comparison convention carefully.

Do not rewrite the Pratt parser unnecessarily.

---

# Existing operators remain left-associative

Adding right-associative `??` must NOT change existing behavior.

These remain left-associative:

```ars
10 - 3 - 2
a and b and c
a or b or c
a = b = c
```

according to the current parser design.

Only `??` introduced by this task is right-associative.

---

# Grouping overrides associativity

Example:

```ars
(a ?? b) ?? c
```

must explicitly produce left nesting:

```text
NullCoalesceExpression
├── NullCoalesceExpression
│   ├── a
│   └── b
└── c
```

because grouping overrides the default right-associative behavior.

Likewise:

```ars
a ?? (b ?? c)
```

produces the default right-associated structure explicitly.

Grouping remains syntax-only.

No GroupingExpression node.

---

# Primary operands

All currently parseable expressions may appear on either side.

Examples:

```ars
value ?? fallback
null ?? 10
false ?? true
3s ?? 5s
92.5% ?? 80%
"hello" ?? "fallback"
```

Parser does no type checking.

Do not reject odd combinations.

---

# Important: false is NOT null

The parser does not evaluate, but maintain the language design distinction.

Do NOT transform:

```ars
false ?? true
```

into:

```text
OR
```

or otherwise treat `??` as boolean OR.

The syntax must remain NullCoalesceExpression.

Future interpreter behavior will handle null-only fallback.

---

# Zero/empty-string distinction

Likewise, future semantics must be able to distinguish:

```ars
0 ?? 10
"" ?? "fallback"
false ?? true
null ?? fallback
```

Therefore do not normalize `??` into another existing operator representation.

---

# Unary interaction

Existing unary expressions bind more tightly.

Examples:

```ars
-1 ?? 2
```

→

```text
NullCoalesceExpression
├── UnaryExpression(MINUS, 1)
└── 2
```

and:

```ars
not ready ?? fallback
```

uses whatever unary AST the existing TASK 019 parser produces on the left.

Do not change unary parsing.

---

# Unary on fallback

Example:

```ars
value ?? -1
```

must parse with unary MINUS on the right.

Likewise:

```ars
value ?? not ready
```

may parse syntactically.

No type checking.

---

# Missing right operand

These must fail:

```ars
value ??
```

and:

```ars
null ??
```

Parser must consume the `??`, attempt to parse the RHS, encounter EOF, and raise ParserError.

Do not return an incomplete NullCoalesceExpression.

---

# NEWLINE does not continue `??`

Physical source:

```ars
value ??
fallback
```

must fail when RHS parsing encounters NEWLINE.

Do not add implicit line continuation.

---

# Missing right operand before RPAREN

Source:

```ars
(value ??)
```

must fail at RPAREN.

---

# Invalid right prefix

Source:

```ars
value ?? * fallback
```

must fail at STAR.

Do not add STAR prefix semantics.

---

# Missing left operand

Source:

```ars
?? fallback
```

must fail at NULL_COALESCE as an invalid expression-start token.

`??` has no prefix role.

The failed prefix parse must not consume the unsupported NULL_COALESCE token.

---

# Double operator malformed case

Source:

```ars
a ?? ?? b
```

must fail while parsing the right operand at the second NULL_COALESCE.

No parser recovery required.

---

# Comparison/logical regression

Existing expressions such as:

```ars
a = b
a != b
a or b and c
ready and not failed
```

must remain unchanged when no `??` occurs.

---

# RANGE remains unsupported

Do NOT assign binding power to:

```text
RANGE
```

during this task.

Example:

```ars
a ?? 1..10
```

must not suddenly produce a RangeExpression.

With the current partial grammar, parsing may construct the available right expression up to the RANGE and then leave RANGE current.

Do not implement ranges simply to make such mixed expressions complete.

---

# Range before coalescing

Likewise:

```ars
1..10 ?? fallback
```

cannot yet be fully interpreted by the parser because RANGE remains unsupported.

Do not introduce range handling in this task.

TASK 023 will address ranges explicitly.

---

# Calls remain unsupported

Do not implement:

```ars
load() ?? fallback
```

fully yet.

Call parsing belongs to a later postfix milestone.

Do not add CallExpression merely because this is a realistic `??` use case.

Use ordinary identifiers in tests:

```ars
loaded ?? fallback
```

---

# Member access remains unsupported

Do not implement:

```ars
config.timeout ?? 3s
```

fully yet because:

```text
config.timeout
```

requires member-access parsing.

For TASK 022 use:

```ars
timeout ?? 3s
```

Postfix/member syntax will be added later.

Do not prematurely implement it.

---

# Statement syntax remains unsupported

Do not parse:

```ars
value: source ?? fallback
```

as an assignment statement yet.

The expression:

```ars
source ?? fallback
```

can now be parsed independently.

COLON statement grammar remains for a later milestone.

---

# AST dependencies

`NullCoalesceExpression` must remain independent of:

```text
TokenType
Lexer
Parser
Validator
Interpreter
Runtime
```

The Parser performs token → AST translation.

---

# No general special-operator hierarchy

Do not create speculative structures such as:

```text
SpecialExpression
ShortCircuitExpression
CoalescingOperator
LazyBinaryExpression
```

A dedicated:

```text
NullCoalesceExpression
```

is sufficient.

---

# Tests

Add focused tests, preferably:

```text
tests/ast/test_null_coalesce_expression.py
tests/parser/test_null_coalesce_expressions.py
```

or equivalent existing test organization.

Do not remove previous expression tests.

---

# AST tests

## Hierarchy

Verify:

```text
NullCoalesceExpression
```

is an:

```text
Expression
Node
```

---

## Fields

Construct one directly and verify:

```text
line
column
left
right
```

---

## Position

Verify the node starts at its left expression position.

---

## Equality

Equivalent nodes should compare equal under existing AST value semantics.

---

## Immutability

Preserve current frozen/immutable AST conventions.

---

# Parser tests

## Basic coalescing

Source:

```ars
value ?? fallback
```

Expected NullCoalesceExpression.

---

## Null literal left

```ars
null ?? fallback
```

must parse syntactically.

---

## Literal fallback

```ars
timeout ?? 3s
```

must preserve DurationLiteral on RHS.

---

## Boolean operands

```ars
false ?? true
```

must create NullCoalesceExpression.

Do not translate it to OR.

---

## Right associativity

Source:

```ars
a ?? b ?? c
```

must structurally equal:

```ars
a ?? (b ?? c)
```

and must NOT structurally equal:

```ars
(a ?? b) ?? c
```

---

## Explicit left grouping

Source:

```ars
(a ?? b) ?? c
```

must produce explicit left nesting.

---

## Explicit right grouping

Source:

```ars
a ?? (b ?? c)
```

must produce right nesting.

---

## OR binds tighter

Source:

```ars
a or b ?? c
```

must have OR as the left child of NullCoalesceExpression.

---

## OR on RHS

Source:

```ars
a ?? b or c
```

must have OR as the right child of NullCoalesceExpression.

---

## AND / OR combination

Source:

```ars
a and b or c ?? fallback
```

verify correct current precedence.

---

## Arithmetic on both sides

Source:

```ars
a + 1 ?? b * 2
```

must have ADD on left and MULTIPLY on right.

---

## Comparisons on both sides

Source:

```ars
a = b ?? c != d
```

must have EQUAL left and NOT_EQUAL right.

---

## Unary left

```ars
-1 ?? 2
```

must preserve UnaryExpression on left.

---

## Unary right

```ars
value ?? -1
```

must preserve UnaryExpression on right.

---

## Source position

Use source such as:

```text
"   value ?? fallback"
```

and verify NullCoalesceExpression begins at Identifier `value`, not at `??`.

---

## Missing RHS EOF

```ars
value ??
```

must raise ParserError.

---

## Missing RHS NEWLINE

Physical source:

```ars
value ??
fallback
```

must fail at NEWLINE.

---

## Missing RHS RPAREN

```ars
(value ??)
```

must fail at RPAREN.

---

## Invalid RHS

```ars
value ?? * fallback
```

must fail at STAR.

---

## Missing left expression

```ars
?? fallback
```

must fail at NULL_COALESCE.

---

## Repeated malformed operator

```ars
a ?? ?? b
```

must fail.

---

# Existing operator regression

Verify existing:

```ars
1 + 2 * 3
a = b
a != b
a or b and c
ready and not failed
```

still produce the same AST structure as before.

---

# Range remains unimplemented

Add an explicit regression proving TASK 022 did not register RANGE as an infix expression.

Do not add RangeExpression.

---

# Call/member remain unimplemented

Add or retain regression assertions proving this task did not introduce postfix parsing.

---

# Lexer → Parser → AST integration

Use the real Lexer for representative inputs:

```ars
value ?? fallback
null ?? 10
false ?? true
a ?? b ?? c
a or b ?? c
a ?? b or c
a + 1 ?? b * 2
a = b ?? c != d
value ?? -1
```

Verify:

```text
SOURCE
 ↓
LEXER
 ↓
NULL_COALESCE token
 ↓
Pratt Parser
 ↓
NullCoalesceExpression
```

---

# Lexer regression

`??` must still be exactly one:

```text
TokenType.NULL_COALESCE
```

Do not alter lexer longest-match behavior.

Bare:

```text
?
```

remains lexically unsupported.

---

# Full regression

Run:

```text
python -m pytest
```

All existing lexer, AST, cursor, primary, grouping, unary, arithmetic, comparison, and logical tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- runtime null checking;
- lazy evaluation;
- short-circuit execution;
- false/truthiness semantics;
- RANGE parsing;
- RangeExpression;
- calls;
- member access;
- indexing;
- list literals;
- assignments;
- constant declarations;
- Program;
- statements;
- blocks;
- functions;
- if;
- loops;
- validator;
- interpreter;
- runtime.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. NullCoalesceExpression exists.
2. it is independent from TokenType.
3. `??` parses through the existing Pratt expression parser.
4. `??` has lower precedence than `or`.
5. `??` is right-associative.
6. grouping can override its default associativity.
7. arithmetic/comparison/logical expressions compose correctly with it.
8. unary expressions compose correctly with it.
9. Parser performs no null/truthiness evaluation.
10. false is not converted into OR behavior.
11. missing RHS produces ParserError.
12. NEWLINE does not implicitly continue `??`.
13. RANGE remains unimplemented.
14. postfix expressions remain unimplemented.
15. statements remain unimplemented.
16. all existing tests remain green.
17. full project test suite passes.
18. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact AST/parser null-coalescing functionality added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## AST design

Confirm NullCoalesceExpression is a dedicated ARS AST node and does not store TokenType/Token/runtime callable.

## Precedence

Confirm effective precedence now is:

```text
unary
* / %
+ -
comparisons / is / in
and
or
??
```

## Associativity

Confirm `??` is right-associative and existing infix operators retain their previous associativity.

## Semantics boundary

Explicitly confirm that parser does NOT implement runtime null checking, truthiness, lazy evaluation, or fallback execution.

## Ambiguities

Report any conflict with the authoritative ARS 0.0.1 specification regarding `??` precedence or associativity.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PRIMARY / GROUPING ✅
UNARY ✅
ARITHMETIC ✅
COMPARISONS ✅
LOGICAL AND/OR ✅
NULL COALESCING ✅
RANGES ❌
POSTFIX EXPRESSIONS ❌
STATEMENTS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: range expressions`

Do not implement it.
