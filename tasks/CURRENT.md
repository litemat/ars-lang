# TASK 020 — Parser: arithmetic binary expressions and precedence

## Goal

Implement arithmetic binary expressions in the ARS Pratt expression parser.

This milestone adds AST and parser support for binary:

```ars
+
-
*
/
%
```

Examples:

```ars
1 + 2
10 - 3
2 * 5
10 / 2
10 % 3
```

and correct precedence/associativity:

```ars
1 + 2 * 3
(1 + 2) * 3
10 - 3 - 2
-2 * 4 + 1
```

Do NOT implement:

- comparison operators;
- equality;
- logical `and` / `or`;
- `is`;
- `in`;
- ranges;
- null coalescing;
- calls;
- member access;
- indexing;
- statements;
- Program parsing;
- evaluation.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- arithmetic/expression/precedence sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- AST foundation tests
- unary-expression tests
- grouping tests
- primary-expression tests
- parser cursor tests

Current target remains:

```text
ARS 0.0.1
```

Do not implement later-version features.

---

# Existing expression support

The parser currently supports:

```text
primary expressions
grouping
unary + / - / not
```

through a Pratt-style entry point conceptually equivalent to:

```python
parse_expression(min_binding_power: int = 0) -> Expression
```

Preserve all existing behavior.

---

# New AST types

Add:

```text
BinaryOperator
BinaryExpression
```

to:

```text
ars/ast.py
```

Do not add comparison/logical/range-specific AST nodes yet.

---

# BinaryOperator

Create an ARS-owned binary operator representation.

Preferred conceptual form:

```python
class BinaryOperator(Enum):
    ADD = "+"
    SUBTRACT = "-"
    MULTIPLY = "*"
    DIVIDE = "/"
    MODULO = "%"
```

Names may vary slightly if existing project conventions suggest better names.

The important requirement is that the AST owns the semantic operator representation.

Do NOT store:

```python
TokenType.PLUS
TokenType.MINUS
TokenType.STAR
TokenType.SLASH
TokenType.MOD
```

inside BinaryExpression.

Do NOT store lexer Token objects.

Do NOT store Python runtime callables such as:

```python
operator.add
operator.sub
operator.mul
```

Parser must translate lexical TokenType into ARS BinaryOperator.

---

# Separation from UnaryOperator

Do NOT reuse UnaryOperator for binary operations.

Even though these source symbols overlap:

```text
+
-
```

they represent distinct syntactic roles.

Example:

```ars
-10 + 20
```

must contain:

```text
UnaryOperator.MINUS
```

for the prefix operator and:

```text
BinaryOperator.ADD
```

for the infix operator.

Keep unary and binary operator enums/types separate.

---

# BinaryExpression

Create:

```text
BinaryExpression
```

deriving from:

```text
Expression
```

Required conceptual fields:

```python
line: int
column: int
left: Expression
operator: BinaryOperator
right: Expression
```

Example:

```ars
1 + 2
```

becomes conceptually:

```text
BinaryExpression(ADD)
├── NumberLiteral(1)
└── NumberLiteral(2)
```

---

# BinaryExpression source position

The BinaryExpression begins where its left expression begins.

For:

```ars
1 + 2
```

BinaryExpression starts at column 1.

For:

```ars
-1 + 2
```

BinaryExpression also starts at column 1 because its left expression begins with unary `-`.

Conceptually:

```python
BinaryExpression(
    line=left.line,
    column=left.column,
    ...
)
```

Do not use the operator token position as the whole BinaryExpression position.

The operator token does not need to survive inside the AST.

---

# AST immutability

Preserve current AST design.

BinaryExpression should remain an immutable AST value object if existing AST nodes are immutable.

Do not add mutation APIs or evaluation behavior.

---

# No evaluation

Do NOT implement:

```text
1 + 2 → 3
```

during parsing.

Parser produces syntax trees only.

The future interpreter owns arithmetic semantics.

Examples such as:

```ars
"hello" - false
```

may parse syntactically if the grammar allows expressions in those positions.

Do not type-check operands.

---

# Required parser mapping

Implement token translation:

```text
PLUS
    ↓
BinaryOperator.ADD

MINUS
    ↓
BinaryOperator.SUBTRACT

STAR
    ↓
BinaryOperator.MULTIPLY

SLASH
    ↓
BinaryOperator.DIVIDE

MOD
    ↓
BinaryOperator.MODULO
```

Do not include any other token types in the binary arithmetic operator table.

---

# Pratt infix loop

Extend the expression parser from:

```text
parse prefix
return expression
```

to the initial real Pratt shape:

```text
parse_expression(min_bp)
    ↓
parse prefix
    ↓
left
    ↓
while current token is supported infix operator
      and binding power allows it:

        consume operator
        parse right expression
        build BinaryExpression
        assign as new left

    ↓
return left
```

Keep this implementation focused and readable.

Do not build a general operator framework beyond what these five arithmetic operators require.

---

# Precedence

Required arithmetic precedence:

```text
higher:
    * / %

lower:
    + -
```

Therefore:

```ars
1 + 2 * 3
```

must parse as:

```text
ADD
├── 1
└── MULTIPLY
    ├── 2
    └── 3
```

NOT:

```text
MULTIPLY
├── ADD
│   ├── 1
│   └── 2
└── 3
```

---

# Binding powers

Use Pratt binding powers internally.

Exact numeric values are implementation details.

Conceptually something equivalent to:

```text
+ -     lower binding power
* / %   higher binding power
```

For example:

```text
+ -     10
* / %   20
```

is acceptable.

Do not expose these numbers through public AST APIs.

---

# Associativity

All arithmetic binary operators in this milestone are LEFT-associative.

Therefore:

```ars
10 - 3 - 2
```

must parse as:

```text
SUBTRACT
├── SUBTRACT
│   ├── 10
│   └── 3
└── 2
```

Equivalent meaning:

```text
(10 - 3) - 2
```

NOT:

```text
10 - (3 - 2)
```

Likewise:

```ars
20 / 5 / 2
```

must associate left.

---

# Pratt left-associative rule

Choose left/right binding powers so that operators of equal precedence associate left.

For example, a conventional Pratt strategy may use:

```text
left_bp = precedence
right_bp = precedence + 1
```

or another equivalent formulation.

Use one consistent implementation.

Document the chosen convention briefly in code only if needed for readability.

Do not hard-code special cases per expression.

---

# Grouping overrides precedence

Existing grouping must override normal arithmetic precedence.

Example:

```ars
(1 + 2) * 3
```

must parse as:

```text
MULTIPLY
├── ADD
│   ├── 1
│   └── 2
└── 3
```

Grouping remains syntax-only.

Do not add GroupingExpression.

---

# Unary binds tighter than arithmetic binary

Existing unary expressions must bind more tightly than the new arithmetic operators.

Example:

```ars
-2 * 3
```

must parse as:

```text
MULTIPLY
├── UnaryExpression(MINUS)
│   └── 2
└── 3
```

NOT:

```text
UnaryExpression(MINUS)
└── MULTIPLY
    ├── 2
    └── 3
```

Likewise:

```ars
not ready + 1
```

should follow the established prefix-binding behavior.

Do not type-check whether such expression combinations make semantic sense.

---

# Unary on the right side

Example:

```ars
1 + -2
```

must parse as:

```text
ADD
├── 1
└── UnaryExpression(MINUS)
    └── 2
```

Likewise:

```ars
1 * +2
```

must parse successfully.

---

# Prefix/infix role distinction

PLUS and MINUS have both prefix and infix roles.

Examples:

```ars
+1
```

→ UnaryOperator.PLUS

```ars
1 + 2
```

→ BinaryOperator.ADD

```ars
-1
```

→ UnaryOperator.MINUS

```ars
1 - 2
```

→ BinaryOperator.SUBTRACT

Parser context decides which role applies.

Do not make Lexer distinguish unary/binary operator tokens.

---

# Arithmetic chains

These must parse correctly:

```ars
1 + 2 + 3
1 * 2 * 3
1 + 2 - 3
8 / 2 * 4
10 % 3 + 1
1 + 2 * 3 - 4 / 2
```

Do not evaluate them.

Only AST structure matters.

---

# Mixed precedence example

Source:

```ars
1 + 2 * 3 - 4 / 2
```

should structurally correspond to:

```text
SUBTRACT
├── ADD
│   ├── 1
│   └── MULTIPLY
│       ├── 2
│       └── 3
└── DIVIDE
    ├── 4
    └── 2
```

Exact repr is not required.

Test structural node relationships.

---

# Grouped mixed expression

Example:

```ars
(1 + 2) * (3 - 4)
```

must work using existing grouping plus new binary arithmetic.

---

# Missing right operand

Source:

```ars
1 +
```

must fail when parsing the right-hand expression at EOF.

Raise ParserError.

Do not return an incomplete BinaryExpression.

---

# Missing right operand before NEWLINE

Physical source:

```ars
1 +
2
```

must fail at NEWLINE.

Do NOT automatically continue an arithmetic expression across a physical NEWLINE in this milestone.

NEWLINE remains statement structure.

Line continuation rules are not being added here.

---

# Missing right operand before RPAREN

Example:

```ars
(1 +)
```

must fail at RPAREN while trying to parse the right operand.

Do not silently treat the expression as `1`.

---

# Invalid operator sequence

Source:

```ars
1 * / 2
```

must fail when right-side parsing encounters SLASH in prefix position.

SLASH is not a unary operator.

No parser recovery required.

---

# Consecutive plus/minus can be valid through unary syntax

Because PLUS/MINUS are valid unary operators:

```ars
1 + +2
1 + -2
1 - -2
```

can parse successfully.

However remember lexical comment interaction:

```ars
1--2
```

contains `--` and therefore the lexer treats the rest of that physical line as a comment.

Do NOT change lexer comment semantics.

To express subtraction of a negative value, use syntax that does not create `--`, for example:

```ars
1 - -2
```

with whitespace, or:

```ars
1 - (-2)
```

Add a regression test for this interaction if useful.

---

# `%` arithmetic versus percentage literal

Lexer already distinguishes:

```ars
80%
```

as:

```text
PERCENTAGE("80%")
```

and:

```ars
80 % 3
```

as:

```text
NUMBER(80)
MOD
NUMBER(3)
```

Parser must preserve this distinction.

Example:

```ars
80 % 3
```

→ BinaryExpression(MODULO)

But:

```ars
80%
```

→ PercentageLiteral

Do not change lexer behavior.

---

# Percentage operands

Syntactically:

```ars
80% + 5%
```

may parse as a BinaryExpression because parser does not type-check.

Whether percentage arithmetic is valid is future validation/runtime behavior.

Do not reject it in Parser.

---

# Duration operands

Likewise:

```ars
3s + 2s
```

can parse syntactically.

Do not implement duration arithmetic semantics.

---

# String operands

Parser may syntactically accept:

```ars
"a" + "b"
```

No string concatenation semantics are implemented yet.

Do not evaluate or validate.

---

# Comparisons remain unsupported

Do NOT add infix parsing for:

```text
=
!=
<
<=
>
>=
```

Source:

```ars
1 + 2 = 3
```

must parse the arithmetic left portion:

```text
1 + 2
```

and leave:

```text
EQ
```

current.

This proves comparison parsing was not accidentally added.

---

# Logical operators remain unsupported

Do NOT parse infix:

```text
AND
OR
IS
IN
```

Example:

```ars
a + b and c
```

must parse arithmetic `a + b` and leave AND current.

Prefix `not` remains supported from TASK 019.

---

# Range remains unsupported

Source:

```ars
1 + 2..10
```

must parse arithmetic expression:

```text
1 + 2
```

and leave RANGE current.

Do not assign RANGE a binding power yet.

---

# Null coalescing remains unsupported

Source:

```ars
1 + 2 ?? fallback
```

must leave NULL_COALESCE after parsing arithmetic.

---

# Calls/member access remain unsupported

Do NOT add postfix processing.

Example:

```ars
foo + bar()
```

current behavior may parse:

```text
foo + bar
```

and leave LPAREN current.

Do not attempt to correct this by adding CallExpression early.

Likewise:

```ars
foo + response.data
```

must not gain member-access parsing.

Postfix syntax belongs to a later milestone.

---

# Parser stops at unsupported infix token

The Pratt loop should consume only operators registered for TASK 020.

If current token is not an arithmetic binary operator, expression parsing stops and returns the expression parsed so far.

This is important for future grammar composition.

Do not treat every punctuation/operator token as a parser error automatically.

---

# Binary AST independence

`BinaryExpression` and `BinaryOperator` must not depend on:

```text
TokenType
Lexer
Parser
runtime
interpreter
```

Parser performs the translation.

---

# No general precedence registry

Do not create a large future-facing table containing operators not implemented yet.

A focused arithmetic mapping is appropriate:

conceptually:

```python
_ARITHMETIC_INFIX = {
    TokenType.PLUS: (...),
    TokenType.MINUS: (...),
    TokenType.STAR: (...),
    TokenType.SLASH: (...),
    TokenType.MOD: (...),
}
```

This mapping belongs in Parser, not AST.

Keep it local and explicit.

---

# Tests

Add focused AST/parser tests.

Preferred:

```text
tests/ast/test_binary_expression.py
tests/parser/test_arithmetic_expressions.py
```

Do not remove prior expression tests.

---

# AST tests

## BinaryOperator members

Verify:

```text
ADD
SUBTRACT
MULTIPLY
DIVIDE
MODULO
```

exist with intended ARS spelling.

---

## BinaryExpression hierarchy

Verify BinaryExpression is:

```text
Expression
Node
```

---

## BinaryExpression fields

Construct directly and verify:

```text
line
column
left
operator
right
```

---

## BinaryExpression equality

Equivalent immutable trees compare equal according to existing AST semantics.

---

## BinaryExpression immutability

Preserve frozen AST behavior.

---

# Parser tests

## Addition

Source:

```ars
1 + 2
```

Expected BinaryExpression(ADD).

---

## Subtraction

```ars
10 - 3
```

---

## Multiplication

```ars
2 * 5
```

---

## Division

```ars
10 / 2
```

---

## Modulo

```ars
10 % 3
```

---

## Precedence

Source:

```ars
1 + 2 * 3
```

Verify multiplication is right child of ADD.

---

## Reverse precedence shape

Source:

```ars
1 * 2 + 3
```

must become:

```text
ADD
├── MULTIPLY
│   ├── 1
│   └── 2
└── 3
```

---

## Grouping override

```ars
(1 + 2) * 3
```

must make ADD the left child of MULTIPLY.

---

## Left associativity subtraction

```ars
10 - 3 - 2
```

must parse as:

```text
(10 - 3) - 2
```

---

## Left associativity division

```ars
20 / 5 / 2
```

must parse as:

```text
(20 / 5) / 2
```

---

## Equal precedence mixed multiplication/division

Test:

```ars
8 / 2 * 4
```

must associate left.

---

## Equal precedence add/subtract

Test:

```ars
10 + 5 - 3
```

must associate left.

---

## Unary precedence

Source:

```ars
-2 * 3
```

must have UnaryExpression as left child of MULTIPLY.

---

## Unary on right

Source:

```ars
1 + -2
```

must have unary MINUS as ADD right child.

---

## NOT prefix regression

Ensure existing:

```ars
not ready
```

still parses correctly.

---

## Nested unary arithmetic

Test:

```ars
- -2 * +3
```

with lexical spacing required for `--`.

---

## Complex precedence

Test:

```ars
1 + 2 * 3 - 4 / 2
```

assert the intended AST structure.

---

## Grouped complex precedence

Test:

```ars
(1 + 2) * (3 - 4)
```

---

## Percentage literal regression

Source:

```ars
80%
```

must remain PercentageLiteral.

---

## MOD operator distinction

Source:

```ars
80 % 3
```

must become BinaryExpression(MODULO).

---

## Duration operands syntactically allowed

Example:

```ars
3s + 2s
```

should parse to ADD without semantic validation.

---

## String operands syntactically allowed

Example:

```ars
"a" + "b"
```

should parse syntactically.

---

## Missing RHS EOF

Source:

```ars
1 +
```

must raise ParserError at EOF.

---

## Missing RHS NEWLINE

Physical source:

```ars
1 +
2
```

must fail at NEWLINE.

---

## Missing RHS RPAREN

Source:

```ars
(1 +)
```

must fail at RPAREN.

---

## Invalid RHS prefix operator

Source:

```ars
1 * / 2
```

must fail at SLASH.

---

## Comparison not implemented

Source:

```ars
1 + 2 = 3
```

must return arithmetic ADD expression and leave EQ current.

---

## Logical AND not implemented

Source:

```ars
a + b and c
```

must leave AND current.

---

## Range not implemented

Source:

```ars
1 + 2..10
```

must leave RANGE current.

---

## Null coalescing not implemented

Source:

```ars
1 + 2 ?? fallback
```

must leave NULL_COALESCE current.

---

## Call remains unsupported

Verify parser did not introduce call parsing.

---

## Member access remains unsupported

Verify parser did not introduce member access.

---

# Lexer → Parser → AST integration

Use real Lexer for representative expressions:

```ars
1 + 2
1 + 2 * 3
(1 + 2) * 3
-2 * 4 + 1
80 % 3
3s + 2s
```

Verify source passes through:

```text
SOURCE
 ↓
LEXER
 ↓
TOKENS
 ↓
PARSER
 ↓
BinaryExpression / UnaryExpression / literals
```

---

# `--` regression

Use real Lexer to confirm:

```ars
1--2
```

does NOT become subtraction followed by unary minus.

Existing lexer semantics interpret `--` as the start of a comment.

Do not change this.

Test a valid alternative:

```ars
1 - -2
```

which should parse as:

```text
SUBTRACT
├── 1
└── UnaryExpression(MINUS)
    └── 2
```

---

# Existing regressions

All previous:

```text
cursor
primary
grouping
unary
AST
lexer
```

tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- comparison BinaryOperator members;
- equality parsing;
- LT/LTE/GT/GTE;
- logical AND;
- logical OR;
- IS;
- IN;
- RangeExpression;
- NullCoalesceExpression;
- calls;
- member access;
- indexing;
- collections;
- assignments;
- constant declarations;
- Program;
- statements;
- blocks;
- functions;
- return;
- if;
- loops;
- validator;
- interpreter;
- runtime.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. BinaryOperator exists independently from TokenType.
2. BinaryExpression exists.
3. binary + parses.
4. binary - parses.
5. binary \* parses.
6. binary / parses.
7. binary % parses.
8. multiplication/division/modulo bind tighter than addition/subtraction.
9. all arithmetic binary operators are left-associative.
10. grouping overrides precedence.
11. unary expressions bind tighter than binary arithmetic.
12. parser performs no arithmetic evaluation/type checking.
13. missing RHS reports ParserError.
14. `%` remains distinct from percentage literals.
15. `--` comment behavior remains unchanged.
16. comparison/logical/range/null-coalescing/postfix parsing remains unimplemented.
17. all existing tests remain green.
18. full project test suite passes.
19. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact BinaryOperator/BinaryExpression and arithmetic parser support.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Pratt behavior

Explain the arithmetic binding powers and left-associativity convention briefly.

## AST design

Confirm BinaryOperator is ARS-owned and BinaryExpression does not store TokenType or Python runtime callables.

## Lexer interactions

Confirm `%`/PERCENTAGE and `--`/MINUS behavior remain correct.

## Decisions

Only decisions authorized by this task.

## Ambiguities

Any arithmetic/precedence ambiguity found in ARS 0.0.1.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PARSER CURSOR ✅
PRIMARY EXPRESSIONS ✅
GROUPING ✅
UNARY EXPRESSIONS ✅
ARITHMETIC BINARY EXPRESSIONS ✅
COMPARISONS / LOGIC ❌
RANGES / NULL COALESCE ❌
POSTFIX EXPRESSIONS ❌
STATEMENTS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: comparison and logical binary expressions`

Do not implement it.
