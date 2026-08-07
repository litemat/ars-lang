# TASK 019 — Parser: unary expressions

## Goal

Implement ARS unary expressions.

This milestone adds parsing and AST representation for:

```ars
-10
+10
not ready
```

and recursive/nested forms such as:

```ars
- -10
not not ready
-(10)
not (ready)
```

Supported unary operators for this milestone:

```text
+
-
not
```

Do NOT implement binary arithmetic, comparisons, logical infix operators, ranges, null coalescing, calls, member access, statements, Program parsing, validation, or evaluation.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- unary/expression/precedence sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- AST foundation tests
- parser cursor tests
- primary-expression tests
- grouping/Pratt foundation tests

Current target remains:

```text
ARS 0.0.1
```

Do not implement ARS 0.0.2 or ARS 0.0.3 behavior.

---

# Existing expression parser

The Parser currently supports:

```text
primary expressions
+
parenthesized grouping
```

through an expression entry point conceptually equivalent to:

```python
parse_expression(min_binding_power: int = 0) -> Expression
```

Current primary AST nodes include:

```text
Identifier
NumberLiteral
StringLiteral
BooleanLiteral
NullLiteral
DurationLiteral
PercentageLiteral
```

Grouping is syntax-only and returns the inner expression node directly.

Preserve all existing behavior.

---

# New AST types

Add:

```text
UnaryOperator
UnaryExpression
```

to:

```text
ars/ast.py
```

Do not add any binary-expression AST types yet.

---

# UnaryOperator

Create an ARS-owned operator representation.

Preferred conceptual form:

```python
class UnaryOperator(Enum):
    PLUS = "+"
    MINUS = "-"
    NOT = "not"
```

Using `StrEnum` is also acceptable if it cleanly matches the project's Python version and conventions.

The important architectural requirement is:

```text
AST must NOT depend on lexer TokenType for operator semantics.
```

Do NOT represent AST operators as:

```python
TokenType.MINUS
TokenType.PLUS
TokenType.NOT
```

Do NOT store the original Token object as the operator.

Do NOT use Python callables such as:

```python
operator.neg
operator.pos
operator.not_
```

ARS owns its own operator semantics.

---

# Why AST operators are independent

The architecture remains:

```text
TokenType.MINUS
        ↓ parser translation
UnaryOperator.MINUS
        ↓ future interpreter
ARS unary-minus semantics
```

This keeps layers separated:

```text
Lexer tokens
    ↓
Parser
    ↓
ARS AST
    ↓
Interpreter
```

Do not leak lexer or Python-runtime implementation details into the AST.

---

# UnaryExpression

Create:

```text
UnaryExpression
```

deriving from:

```text
Expression
```

Required conceptual fields:

```python
line: int
column: int
operator: UnaryOperator
operand: Expression
```

Example:

```ars
-10
```

becomes conceptually:

```python
UnaryExpression(
    line=1,
    column=1,
    operator=UnaryOperator.MINUS,
    operand=NumberLiteral(
        line=1,
        column=2,
        value=10,
    ),
)
```

---

# UnaryExpression source position

The UnaryExpression begins at the unary operator.

Example:

```ars
-10
```

positions:

```text
MINUS      column 1
NUMBER     column 2
```

Therefore:

```text
UnaryExpression.line   = 1
UnaryExpression.column = 1

operand.line           = 1
operand.column         = 2
```

Do not use the operand position as the UnaryExpression position.

---

# Immutability

Preserve the established AST value-object design.

UnaryExpression and UnaryOperator must not introduce mutable AST state.

If existing AST nodes are frozen dataclasses, UnaryExpression should follow that convention.

Do not add setter APIs.

---

# No evaluation behavior

Do NOT add:

```python
UnaryExpression.evaluate()
UnaryExpression.execute()
UnaryOperator.apply()
```

The AST remains passive syntax data.

The interpreter will define semantics later.

---

# Required parser mapping

Parser token → AST operator mapping:

```text
PLUS
    ↓
UnaryOperator.PLUS

MINUS
    ↓
UnaryOperator.MINUS

NOT
    ↓
UnaryOperator.NOT
```

Do not treat other tokens as unary operators.

---

# Prefix parsing

Extend the prefix stage created during TASK 018.

Conceptually:

```text
parse_expression
       ↓
parse prefix
       ├── PLUS  → unary
       ├── MINUS → unary
       ├── NOT   → unary
       ├── LPAREN → grouping
       └── primary
```

Do not duplicate primary/grouping parsing.

---

# Unary operand

After consuming a unary operator, parse another expression at unary-prefix precedence.

Conceptually:

```text
consume unary operator
        ↓
parse operand
        ↓
build UnaryExpression
```

The implementation should support recursive unary expressions naturally.

---

# Prefix binding power

TASK 018 introduced the Pratt-style signature:

```python
parse_expression(min_binding_power=0)
```

Unary expressions should now establish a parser-internal prefix binding power.

A small internal constant is appropriate, conceptually:

```python
_PREFIX_BINDING_POWER = ...
```

It should represent that unary prefix operators bind more tightly than the binary operators that will be added in later milestones.

The exact numeric value is an implementation detail.

For example, a high value such as:

```text
100
```

is acceptable.

Do NOT create the complete future precedence table yet.

Do NOT assign binding powers to:

```text
+
-
*
/
%
=
<
>
and
or
..
??
```

in their binary roles.

Only establish what unary parsing needs now.

---

# Important future Pratt behavior

The design should be extendable toward:

```text
parse_expression(min_bp)
    ↓
parse prefix
    ↓
left
    ↓
future infix/postfix loop
```

Eventually something such as:

```ars
-2 * 3
```

must naturally mean an expression whose unary minus binds to `2` before multiplication.

But binary multiplication parsing is NOT part of TASK 019.

For now:

```ars
-2 * 3
```

must parse only the unary `-2` expression and leave STAR current.

---

# Unary plus

Source:

```ars
+10
```

must become:

```text
UnaryExpression
operator = PLUS
operand = NumberLiteral(10)
```

Do NOT collapse it to NumberLiteral(10) in the parser.

Even if unary plus later has no observable value effect, it is still explicit ARS syntax and should survive in AST.

---

# Unary minus

Source:

```ars
-10
```

must become:

```text
UnaryExpression(
    MINUS,
    NumberLiteral(10)
)
```

Do NOT create:

```text
NumberLiteral(-10)
```

Negative values are not lexer literals.

The lexer correctly emits:

```text
MINUS
NUMBER(10)
```

The AST must preserve that syntax distinction.

---

# Logical NOT

ARS uses keyword:

```ars
not
```

for logical negation.

Example:

```ars
not ready
```

must become:

```text
UnaryExpression(
    operator = NOT,
    operand = Identifier("ready")
)
```

Do NOT add symbolic:

```text
!
```

logical negation.

Bare `!` remains lexically unsupported.

---

# Recursive unary expressions

Unary operands may themselves begin with unary operators.

Example:

```ars
not not ready
```

must produce conceptually:

```text
UnaryExpression(NOT)
└── UnaryExpression(NOT)
    └── Identifier("ready")
```

Likewise:

```ars
+ -10
```

may produce:

```text
PLUS
└── MINUS
    └── NumberLiteral(10)
```

according to normal recursive prefix parsing.

---

# IMPORTANT: `--` is comment syntax

ARS line comments use:

```text
--
```

and lexer longest-match gives comments priority over MINUS.

Therefore source:

```ars
--10
```

is NOT double unary minus.

It is a comment.

Do not modify lexer behavior to make this a unary expression.

If the user wants two minus operators, lexical separation is required, for example:

```ars
- -10
```

or grouping:

```ars
-(-10)
```

This is an intentional consequence of existing ARS comment syntax.

Add a regression test documenting this interaction.

---

# `- -10`

Source:

```ars
- -10
```

tokens conceptually:

```text
MINUS
MINUS
NUMBER(10)
EOF
```

must become nested unary expressions:

```text
MINUS
└── MINUS
    └── NumberLiteral(10)
```

---

# Grouped unary

Existing grouping must work with unary expressions.

Example:

```ars
(-10)
```

must return:

```text
UnaryExpression(MINUS, NumberLiteral(10))
```

Grouping remains syntax-only.

No GroupingExpression node is introduced.

---

# Unary around grouping

Example:

```ars
-(10)
```

must produce:

```text
UnaryExpression(MINUS)
└── NumberLiteral(10)
```

The operand is the expression returned from grouping.

---

# Nested grouping and unary

These should work naturally:

```ars
-((10))
(((-10)))
not (true)
not ((ready))
```

Do not add special-case parsing for these forms.

They should emerge from composition of existing grouping and new unary parsing.

---

# Source positions with grouping

Example:

```ars
-(10)
```

positions conceptually:

```text
MINUS      column 1
LPAREN     column 2
NUMBER     column 3
RPAREN     column 5
```

Result:

```text
UnaryExpression column 1
NumberLiteral   column 3
```

Grouping does not rewrite child positions.

---

# Operand may be any currently parseable expression

Parser syntax should allow:

```ars
-"hello"
not 10
+3s
-92.5%
```

because type validity is NOT parser responsibility.

Do not reject such combinations in Parser merely because future runtime semantics may not support them.

Later validation/interpreter stages decide whether an operator is valid for an operand type.

Parser answers only:

```text
Is this syntactically an expression?
```

---

# Missing operand

Source:

```ars
-
```

must fail.

Process:

```text
consume MINUS
current becomes EOF
attempt operand expression
ParserError at EOF
```

Do not:

- return incomplete UnaryExpression;
- return NullLiteral;
- swallow the operator;
- leak IndexError.

---

# Missing operand before newline

Source conceptually:

```ars
-
10
```

with a physical NEWLINE after `-` must fail when operand parsing encounters NEWLINE.

Do NOT automatically continue unary expressions across statement NEWLINE.

NEWLINE remains visible grammar.

---

# Missing operand before RPAREN

Source:

```ars
(-)
```

must fail when operand parsing sees RPAREN.

No empty unary operand exists.

---

# Failure rollback

Once a valid unary operator has been recognized and consumed, parser rollback is NOT required if operand parsing fails.

Example:

```ars
-
```

may leave parser current at EOF after raising ParserError.

Transactional backtracking remains out of scope.

---

# Unsupported STAR prefix

Source:

```ars
*10
```

must still fail at STAR.

STAR is not a unary operator in ARS 0.0.1.

Failure must not consume STAR when it is encountered as the initial unsupported prefix token.

---

# Unsupported SLASH/MOD

Do not invent:

```text
/expr
%expr
```

unary semantics.

They remain invalid expression starts.

---

# Binary operators remain unimplemented

Source:

```ars
1 + 2
```

must retain TASK 018 temporary behavior:

```text
parse NumberLiteral(1)
leave PLUS current
```

PLUS is only unary when it occurs in prefix position.

Do NOT implement binary PLUS yet.

---

# Prefix PLUS versus future binary PLUS

The same token:

```text
PLUS
```

will eventually have different parser roles depending on context.

Examples:

```ars
+10
```

prefix:

```text
UnaryOperator.PLUS
```

Future:

```ars
10 + 20
```

infix:

```text
BinaryOperator.ADD
```

Do not try to encode both roles into one AST operator type.

TASK 019 only implements the unary role.

---

# Prefix MINUS versus future binary MINUS

Likewise:

```ars
-10
```

uses:

```text
UnaryOperator.MINUS
```

Future:

```ars
10 - 5
```

will use a separate binary operator representation.

Do not create BinaryOperator now.

---

# NOT remains prefix-only

Current ARS `not` is a unary keyword operator.

Do not implement any infix use for NOT.

---

# `and`, `or`, `is`, `in`

These tokens remain unsupported by TASK 019's expression infix layer.

Calling expression parser with:

```text
AND
OR
IS
IN
```

as the initial token must still fail unless that token is valid through another already-defined construct.

Do not turn them into unary operators.

---

# Unary followed by unimplemented binary operator

Source:

```ars
-1 + 2
```

TASK 019 expected behavior:

```text
returned AST:
UnaryExpression(
    MINUS,
    NumberLiteral(1)
)

current token:
PLUS
```

Do not consume PLUS.

---

# Unary followed by RANGE

Source:

```ars
-1..10
```

must currently parse:

```text
UnaryExpression(
    MINUS,
    NumberLiteral(1)
)
```

and leave:

```text
RANGE
```

current.

Do NOT construct a RangeExpression yet.

---

# Unary with null coalescing

Source:

```ars
not value ?? fallback
```

in this milestone parses the unary prefix expression available under current grammar and leaves NULL_COALESCE for the future infix stage.

Do not implement null-coalescing precedence now.

Avoid tests that attempt to lock down final semantic precedence between NOT and future infix operators beyond the prefix behavior required by this milestone.

---

# Calls/member access remain unimplemented

Source:

```ars
-notify()
```

must not gain call support merely because unary parsing exists.

Likewise:

```ars
not response.ready
```

must not gain member-access parsing yet.

Postfix expressions are a future milestone.

Only parse functionality currently available through primary/grouping/unary.

---

# AST dependencies

`ars/ast.py` must remain independent from:

```text
ars/lexer.py
Parser
runtime
interpreter
```

If importing TokenType into AST merely to represent operators seems convenient, do NOT do it.

Translate TokenType → UnaryOperator inside Parser.

---

# Recommended AST shape

Conceptually:

```python
from enum import Enum

class UnaryOperator(Enum):
    PLUS = "+"
    MINUS = "-"
    NOT = "not"


@dataclass(...)
class UnaryExpression(Expression):
    operator: UnaryOperator
    operand: Expression
```

Adapt to existing dataclass conventions.

Do not copy this verbatim if the existing AST style differs.

---

# Recommended parser shape

Conceptually:

```python
def _parse_prefix(self) -> Expression:
    token = self.current()

    if token.type in unary operators:
        operator_token = self.advance()
        operand = self.parse_expression(_PREFIX_BINDING_POWER)

        return UnaryExpression(
            line=operator_token.line,
            column=operator_token.column,
            operator=...,
            operand=operand,
        )

    if token.type is TokenType.LPAREN:
        return self._parse_grouping()

    return self._parse_primary()
```

Exact structure may differ.

Keep one clear TokenType → UnaryOperator translation.

---

# No generic operator framework yet

Do not create an elaborate framework covering all future operators.

Do not add:

```text
Operator
PrefixOperator
InfixOperator
PostfixOperator
OperatorRegistry
OperatorDefinition
```

unless already required by current architecture.

A small unary enum and mapping are enough.

---

# Tests

Add focused tests.

Preferred files:

```text
tests/ast/test_unary_expression.py
tests/parser/test_unary_expressions.py
```

A single well-organized parser file plus AST tests is also acceptable.

Do not remove existing tests.

---

# AST tests

## UnaryOperator values

Verify the three operators exist:

```text
PLUS
MINUS
NOT
```

with stable ARS representations.

---

## UnaryExpression hierarchy

Verify UnaryExpression is:

```text
Expression
Node
```

---

## UnaryExpression fields

Construct a UnaryExpression directly and verify:

```text
line
column
operator
operand
```

are retained.

---

## UnaryExpression equality

Equivalent immutable nodes should compare equal according to existing AST semantics.

---

## UnaryExpression immutability

If AST is frozen, verify fields cannot be changed.

---

# Parser tests

## Unary minus integer

Source:

```ars
-10
```

Expected:

```text
UnaryExpression(MINUS)
└── NumberLiteral(10)
```

---

## Unary plus integer

Source:

```ars
+10
```

Expected UnaryExpression(PLUS).

---

## NOT identifier

Source:

```ars
not ready
```

Expected:

```text
UnaryExpression(NOT)
└── Identifier("ready")
```

---

## NOT boolean

Source:

```ars
not true
```

must parse syntactically.

No evaluation occurs.

---

## Unary source positions

For:

```ars
-10
```

verify:

```text
UnaryExpression column 1
NumberLiteral column 2
```

---

## Leading whitespace position

Source:

```text
"   -10"
```

verify unary node starts at the actual MINUS column.

---

## Recursive NOT

Source:

```ars
not not ready
```

must produce two nested UnaryExpression nodes.

---

## Double minus with lexical separation

Source:

```ars
- -10
```

must produce nested MINUS unary nodes.

---

## Comment conflict

Real Lexer source:

```ars
--10
```

must remain comment syntax.

Do not change lexer semantics to parse this as double unary minus.

Depending on physical newline presence, resulting token stream follows existing comment behavior.

---

## PLUS then MINUS

Source:

```ars
+ -10
```

must produce nested:

```text
PLUS
└── MINUS
    └── NumberLiteral(10)
```

---

## Grouped unary

Source:

```ars
(-10)
```

must produce UnaryExpression without GroupingExpression wrapper.

---

## Unary around grouping

Source:

```ars
-(10)
```

must produce UnaryExpression(MINUS) around NumberLiteral(10).

---

## Nested grouping

Test:

```ars
(((-10)))
```

---

## NOT grouping

Source:

```ars
not (ready)
```

must work.

---

## Syntactically unusual operand

Test at least one case such as:

```ars
-"hello"
```

or:

```ars
not 10
```

and verify Parser accepts the syntax.

Do not type-check.

---

## Missing operand at EOF

Source:

```ars
-
```

must raise ParserError at EOF.

---

## Missing operand after PLUS

Source:

```ars
+
```

must raise ParserError.

---

## Missing operand after NOT

Source:

```ars
not
```

must raise ParserError.

---

## Operand blocked by NEWLINE

Physical source:

```ars
-
10
```

must fail at NEWLINE rather than silently continuing to NUMBER.

---

## Operand blocked by RPAREN

Source:

```ars
(-)
```

must fail at RPAREN.

---

## STAR is not unary

Source:

```ars
*10
```

must fail at STAR.

Initial unsupported STAR must not be consumed before error.

---

## Binary arithmetic remains unsupported

Source:

```ars
1 + 2
```

must still parse only NumberLiteral(1) and leave PLUS current.

---

## Unary then binary remains partial

Source:

```ars
-1 + 2
```

must return UnaryExpression(-1) and leave PLUS current.

---

## Range remains unsupported

Source:

```ars
-1..10
```

must return unary `-1` and leave RANGE current.

---

## Call remains unsupported

Ensure unary implementation does not add call parsing.

---

## Member access remains unsupported

Ensure unary implementation does not add member parsing.

---

# Lexer → Parser → AST integration

Use real Lexer for representative cases:

```ars
-443
+3.14
not ready
-(10)
- -10
```

Verify complete Token → AST translation for the unary portion.

Do not manually construct all integration tokens.

---

# Existing grouping regression

All TASK 018 grouping tests remain green.

Examples such as:

```ars
(10)
((true))
```

must remain unchanged.

---

# Existing primary regression

All primary parsing remains unchanged.

---

# Existing cursor regression

Parser cursor semantics remain unchanged.

---

# Full regression

Run:

```text
python -m pytest
```

All lexer, AST, and parser tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- BinaryOperator;
- BinaryExpression;
- arithmetic infix parsing;
- STAR precedence;
- PLUS/MINUS infix roles;
- comparisons;
- equality;
- `and`;
- `or`;
- `is`;
- `in`;
- RangeExpression;
- NullCoalesceExpression;
- CallExpression;
- MemberExpression;
- indexing;
- list literals;
- Program;
- statements;
- assignments;
- constant declarations;
- blocks;
- functions;
- return;
- if;
- loops;
- collect;
- except;
- when;
- parser recovery;
- validator;
- interpreter;
- runtime semantics.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. UnaryOperator exists independently from TokenType.
2. UnaryExpression exists.
3. unary PLUS parses.
4. unary MINUS parses.
5. unary NOT parses.
6. nested unary expressions work.
7. grouping composes with unary parsing.
8. UnaryExpression starts at operator position.
9. operand source position is preserved.
10. negative numbers are represented as unary AST, not negative NumberLiteral.
11. missing operands produce ParserError.
12. parser performs no operand type validation.
13. `--` remains comment syntax.
14. binary operator roles remain unimplemented.
15. range/null-coalesce/postfix expressions remain unimplemented.
16. existing grouping/primary/cursor functionality remains green.
17. full project test suite passes.
18. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact AST and parser unary functionality added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## AST design

Confirm UnaryOperator belongs to ARS AST and does not store TokenType/Python callables.

## Parser behavior

Confirm `+`, `-`, and `not` prefix parsing and recursive unary behavior.

## Lexer interaction

Confirm `--` remains line-comment syntax and was not modified for double unary minus.

## Decisions

Only decisions authorized by this task.

## Ambiguities

Any unary/precedence ambiguity discovered in ARS 0.0.1.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PARSER CURSOR ✅
PRIMARY EXPRESSIONS ✅
GROUPING ✅
UNARY EXPRESSIONS ✅
BINARY EXPRESSIONS ❌
STATEMENTS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: arithmetic binary expressions and precedence`

Do not implement it.
