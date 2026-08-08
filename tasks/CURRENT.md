# TASK 029 — Parser: if / elif / else statements

## Goal

Implement ARS conditional statements:

```ars
if condition:
    ...

elif other_condition:
    ...

else:
    ...
```

Examples:

```ars
if ready:
    print("yes")
```

```ars
if response.code = 200:
    status: "healthy"
else:
    status: "unknown"
```

```ars
if response.code = 200:
    status: "healthy"
elif response.code >= 500:
    status: "critical"
else:
    status: "unknown"
```

This milestone adds:

- `IfStatement`;
- `ElifClause`;
- optional `elif` clauses;
- optional `else` block;
- use of the existing reusable `Block`;
- nested `if` statements through existing `parse_statement()` recursion.

Do NOT implement conditional execution yet.

Do NOT implement:

- interpreter semantics;
- truthiness;
- WARN propagation;
- functions;
- loops;
- `except`;
- `when`.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- conditional / if / elif / else / block sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- Block parsing tests
- Program parsing tests
- statement parsing tests
- expression precedence tests

Current target remains:

```text
ARS 0.0.1
```

Do not implement later-version functionality.

---

# Existing parser status

Currently implemented:

```text
SOURCE
 ↓
LEXER
 ↓
TOKENS

EXPRESSIONS ✅

STATEMENTS
├── assignment ✅
├── constant declaration ✅
└── expression statement ✅

PROGRAM ✅
BLOCK / INDENT / DEDENT ✅
```

TASK 029 adds the first compound Statement.

---

# New AST nodes

Add:

```text
IfStatement
ElifClause
```

Suggested hierarchy:

```text
Node
├── Program
├── Block
├── ElifClause
├── Statement
│   ├── AssignmentStatement
│   ├── ConstantDeclaration
│   ├── ExpressionStatement
│   └── IfStatement
└── Expression
```

`IfStatement` derives from:

```text
Statement
```

`ElifClause` derives directly from:

```text
Node
```

Do NOT make ElifClause a Statement.

An `elif` cannot exist independently.

---

# IfStatement structure

Conceptually:

```python
IfStatement(
    line: int,
    column: int,
    condition: Expression,
    then_block: Block,
    elif_clauses: tuple[ElifClause, ...],
    else_block: Block | None,
)
```

Example:

```ars
if ready:
    print("yes")
```

becomes:

```text
IfStatement
├── condition = Identifier("ready")
├── then_block = Block(...)
├── elif_clauses = ()
└── else_block = None
```

---

# ElifClause structure

Conceptually:

```python
ElifClause(
    line: int,
    column: int,
    condition: Expression,
    body: Block,
)
```

Example:

```ars
elif failed:
    status: "failed"
```

stores:

```text
condition = Identifier("failed")
body      = Block(...)
```

Do not introduce an `ElifStatement`.

---

# ELSE representation

Do NOT create an ElseStatement unless the current AST architecture clearly requires one.

Preferred representation:

```text
IfStatement.else_block: Block | None
```

`else` has no condition, so a dedicated production node adds little value here.

---

# Source positions

## IfStatement

Use the consumed:

```text
IF
```

token position.

For:

```ars
if ready:
```

IfStatement starts at the `i` in `if`.

---

## ElifClause

Use the:

```text
ELIF
```

token position.

---

## Blocks

Block positions remain determined by the existing TASK 028 rule.

Do not modify Block source-position behavior.

---

# AST immutability

Preserve existing immutable AST conventions.

Use:

```text
tuple[ElifClause, ...]
```

for elif clauses.

Do not expose mutable branch lists.

---

# No execution behavior

Do NOT add:

```text
evaluate condition
execute branch
truthiness
scope switching
short circuit
```

to AST or Parser.

TASK 029 produces syntax only.

---

# Basic IF grammar

Implement:

```text
IF expression COLON block
```

Conceptually:

```text
consume IF
parse condition expression
require COLON
parse_block()
construct IfStatement
```

The existing:

```python
parse_block()
```

expects the COLON to have already been consumed.

Reuse that contract exactly.

---

# Condition is a full Expression

All currently supported expressions may syntactically be conditions.

Examples:

```ars
if ready:
```

```ars
if response.code = 200:
```

```ars
if port in 1..65535:
```

```ars
if ready and connected:
```

```ars
if value ?? fallback:
```

Parser does not decide whether the resulting type is semantically valid as a condition.

---

# COLON terminates the condition

COLON is not an expression operator.

Example:

```ars
if response.code = 200:
```

`parse_expression()` should naturally stop at COLON after building the equality expression.

Then IF parsing requires COLON.

Do not add a special expression mode solely for conditions.

---

# Missing condition

Source:

```ars
if:
    value: 10
```

must fail because COLON cannot begin an expression.

Do not synthesize:

```text
true
null
```

or any default condition.

---

# Missing COLON

Source:

```ars
if ready
    value: 10
```

must fail when parser expects COLON.

---

# Empty IF block

Existing Block semantics require at least one real Statement.

Therefore:

```ars
if ready:
    -- only comment
```

does not form a valid non-empty block under the current grammar.

Do not change TASK 028 empty-block semantics.

---

# parse_statement dispatch

Extend the existing dispatcher.

Conceptually:

```text
if current == IF:
    parse IfStatement

elif current == CONSTANT_IDENT:
    parse ConstantDeclaration

elif current == IDENT and peek == COLON:
    parse AssignmentStatement

else:
    parse ExpressionStatement
```

Check `IF` before expression fallback.

Do not add ELIF or ELSE as standalone statement branches.

---

# ELIF grammar

After the initial IF block closes, zero or more:

```text
ELIF expression COLON block
```

may follow.

Example:

```ars
if a:
    x: 1
elif b:
    x: 2
elif c:
    x: 3
```

must create:

```text
IfStatement
├── condition = a
├── then_block
├── elif_clauses
│   ├── ElifClause(b)
│   └── ElifClause(c)
└── else_block = None
```

Preserve exact source order.

---

# ELSE grammar

After all ELIF clauses, optionally parse:

```text
ELSE COLON block
```

Example:

```ars
if ready:
    value: 1
else:
    value: 0
```

produces `else_block != None`.

---

# Branch order

Valid grammar:

```text
IF
ELIF*
ELSE?
```

Therefore these are structurally invalid:

```text
ELSE before ELIF
ELIF after ELSE
multiple ELSE
```

Do not accept them as part of the same IfStatement.

---

# Standalone ELIF invalid

Source:

```ars
elif ready:
    value: 1
```

must fail through normal statement dispatch.

Do not introduce recovery that searches backward for a preceding IF.

---

# Standalone ELSE invalid

Likewise:

```ars
else:
    value: 1
```

must fail.

---

# Important DEDENT behavior

TASK 028's:

```python
parse_block()
```

consumes its own closing DEDENT.

Therefore after parsing:

```ars
if ready:
    value: 1
elif failed:
```

the initial IF block parser returns with:

```text
current == ELIF
```

This is exactly what the IF parser needs.

Do NOT require an extra NEWLINE between the closing DEDENT and ELIF.

---

# Blank lines before ELIF

The Lexer/Block parser may consume blank/comment NEWLINEs occurring before the significant dedent/ELIF transition according to the existing indentation contract.

Do not inspect source indentation manually.

After the initial Block is complete, IF parsing should simply check whether current is ELIF.

---

# Parsing multiple ELIF clauses

Conceptually:

```text
while current == ELIF:
    consume ELIF
    parse condition
    require COLON
    parse Block
    append ElifClause
```

Use an immutable tuple in the resulting AST.

---

# ELSE after ELIF

After the ELIF loop:

```text
if current == ELSE:
    consume ELSE
    require COLON
    parse Block
```

Only one ELSE may be consumed.

---

# No `else if`

Do not invent:

```ars
else if condition:
```

as an alternative spelling.

ARS has the explicit:

```text
elif
```

token.

---

# No condition on ELSE

This is invalid:

```ars
else ready:
    ...
```

After ELSE the parser requires COLON.

---

# Compound statement boundary — IMPORTANT

Existing simple statements use post-statement boundary validation:

```text
NEWLINE
DEDENT
EOF
```

A compound statement ending in a Block behaves differently.

Consider:

```ars
if ready:
    a: 1
next: 2
```

The token shape around the end is conceptually:

```text
...
NUMBER(1)
NEWLINE
DEDENT
IDENT("next")
COLON
...
```

`parse_block()` consumes the DEDENT.

Therefore after the entire IfStatement is complete:

```text
current == IDENT("next")
```

There is no remaining NEWLINE token required between the compound statement and the next top-level Statement.

This is valid.

---

# Self-delimiting compound statements

Treat IfStatement as structurally self-delimiting.

Do NOT require the generic simple-statement boundary check after parsing a complete IfStatement.

The Block's indentation structure already established the statement boundary.

This may require a small refactor of `parse_statement()` so that:

```text
simple statement
    → parse
    → validate NEWLINE / DEDENT / EOF

compound IF statement
    → parse complete block structure
    → return directly
```

Keep this refactor narrow.

Do not remove simple-statement boundary protection.

---

# Why simple boundary validation must remain

These must still fail:

```ars
value: 10 20
```

```ars
print("x") value
```

```ars
values[0]
```

Do not weaken the existing boundary checks merely to support IF.

---

# parse_program interaction

`parse_program()` currently:

1. skips top-level NEWLINE separators;
2. repeatedly calls parse_statement().

After a self-delimiting IfStatement, current may already point directly at the next top-level statement.

That is valid.

`parse_program()` should naturally continue its loop.

Do not artificially require/inject NEWLINE.

---

# IF followed by ordinary statement

Critical integration:

```ars
if ready:
    value: 1
next: 2
```

Program must contain:

```text
IfStatement
AssignmentStatement("next")
```

---

# IF at EOF

This must work:

```ars
if ready:
    value: 1
```

with or without final physical newline.

After parsing the Block:

```text
current == EOF
```

---

# IF followed by blank lines

Example:

```ars
if ready:
    value: 1


next: 2
```

must parse normally according to the existing Lexer/Block/Program NEWLINE ownership.

Do not add source-text inspection.

---

# Nested IF

Because:

```text
parse_block()
    uses parse_statement()
```

and:

```text
parse_statement()
    now recognizes IF
```

nested IF should work naturally.

Example:

```ars
if outer:
    if inner:
        value: 1
    result: 2
```

Expected outer Block:

```text
Block
├── IfStatement
└── AssignmentStatement("result")
```

Do not implement nested IF through a special parser path.

---

# Nested IF with ELSE

Example:

```ars
if outer:
    if inner:
        value: 1
    else:
        value: 2
```

The ELSE belongs to the nearest structurally matching inner IF.

The token/DEDENT structure plus recursive parsing should establish this naturally.

Do not create manual "dangling else" heuristics based on source indentation text.

---

# Outer ELSE after nested IF

Example:

```ars
if outer:
    if inner:
        value: 1
else:
    value: 2
```

The final ELSE belongs to outer IF because Lexer DEDENT structure closes the inner and then outer body appropriately.

Trust tokens and recursive Block parsing.

---

# ELIF conditions are full expressions

Support:

```ars
elif response.code >= 500 and response.code < 600:
```

using the existing expression parser.

No special comparison parser is needed.

---

# ELSE block full statement grammar

The else body may contain:

```text
assignments
constant declarations
expression statements
nested IF statements
```

after this task.

No semantic restrictions in Parser.

---

# Constants inside IF

Syntactically:

```ars
if ready:
    #limit: 10
    value: limit
```

may parse.

Do not decide constant scope semantics.

---

# Expression statements inside IF

Example:

```ars
if ready:
    print("ready")
    target.ping()
```

must parse.

---

# No truthiness rules

Parser does not define whether these are valid conditions:

```ars
if 10:
```

```ars
if "hello":
```

```ars
if 1..10:
```

They may be syntactically valid Expressions.

Validator/interpreter semantics come later.

---

# No WARN semantics yet

ARS eventually has special WARN behavior.

TASK 029 does NOT decide how:

```text
WARN
```

behaves in an IF condition.

Do not add runtime condition logic.

---

# No `except`

Do not confuse conditional `else` with future:

```text
except
```

semantics.

EXCEPT remains unsupported.

---

# No `when`

Function guards such as:

```ars
func inspect(target)
    when target.ping():
```

remain future grammar.

Do not introduce WHEN handling.

---

# No ternary expression

Do not add expression syntax resembling:

```text
a if condition else b
```

IF remains a Statement keyword.

---

# No one-line IF

Do not implement:

```ars
if ready: print("yes")
```

Existing Block grammar requires NEWLINE + INDENT.

---

# Multiple ELSE

Source conceptually:

```ars
if a:
    x: 1
else:
    x: 2
else:
    x: 3
```

The first IF statement ends after its ELSE block.

The second ELSE then appears as an invalid standalone statement.

Whole Program parsing must fail.

Do not silently attach both.

---

# ELIF after ELSE

Likewise:

```ars
if a:
    x: 1
else:
    x: 2
elif b:
    x: 3
```

must fail when standalone ELIF is encountered after the completed IfStatement.

---

# Missing ELIF condition

```ars
if a:
    x: 1
elif:
    x: 2
```

must fail at COLON when condition expression is required.

---

# Missing ELIF COLON

```ars
if a:
    x: 1
elif b
    x: 2
```

must fail while requiring COLON.

---

# Missing ELSE COLON

```ars
if a:
    x: 1
else
    x: 2
```

must fail.

---

# Missing branch indentation

Example:

```ars
if ready:
value: 1
```

must continue to fail through existing parse_block behavior.

Same for ELIF/ELSE bodies.

---

# Comment/blank lines after branch header

Existing parse_block supports:

```ars
if ready:
    -- comment

    value: 1
```

and additional blank NEWLINEs before INDENT/significant body according to TASK 028 rules.

Do not reimplement this in IF parsing.

---

# AST example

Source:

```ars
if code = 200:
    status: "ok"
elif code >= 500:
    status: "error"
else:
    status: "other"
```

Conceptually:

```text
IfStatement
├── condition
│   └── EQUAL(code, 200)
├── then_block
│   └── AssignmentStatement(status, "ok")
├── elif_clauses
│   └── ElifClause
│       ├── condition
│       │   └── GTE(code, 500)
│       └── body
│           └── AssignmentStatement(status, "error")
└── else_block
    └── AssignmentStatement(status, "other")
```

---

# Tests

Add focused tests, preferably:

```text
tests/ast/test_if_statement.py
tests/parser/test_if_statements.py
```

or equivalent existing organization.

Do not remove existing Program/Block tests.

---

# AST test — hierarchy

Verify:

```text
IfStatement
```

is:

```text
Statement
Node
```

and not Expression.

Verify:

```text
ElifClause
```

is Node but not Statement.

---

# AST test — fields

Test IfStatement:

```text
condition
then_block
elif_clauses
else_block
```

Test ElifClause:

```text
condition
body
```

---

# AST test — tuples

`elif_clauses` must be immutable ordered tuple.

---

# AST test — equality / immutability

Preserve existing AST value behavior.

---

# Parser test — basic IF

```ars
if ready:
    value: 1
```

must produce IfStatement.

---

# Parser test — complex condition

```ars
if response.code = 200 and ready:
    value: 1
```

verify existing expression precedence in condition.

---

# Parser test — IF ELSE

```ars
if ready:
    value: 1
else:
    value: 0
```

---

# Parser test — IF ELIF

```ars
if a:
    value: 1
elif b:
    value: 2
```

---

# Parser test — multiple ELIF

```ars
if a:
    value: 1
elif b:
    value: 2
elif c:
    value: 3
```

Verify source order.

---

# Parser test — complete chain

```ars
if code = 200:
    status: "healthy"
elif code >= 500:
    status: "critical"
else:
    status: "unknown"
```

Verify exact AST shape.

---

# Parser test — statements inside body

Use:

```ars
if ready:
    #limit: 10
    result: target.ping()
    print(result)
```

Verify Block contains existing statement types.

---

# Parser test — nested IF

```ars
if outer:
    if inner:
        value: 1
    result: 2
```

must parse naturally.

---

# Parser test — nested ELSE binds structurally

Test at least:

```ars
if outer:
    if inner:
        value: 1
    else:
        value: 2
```

Verify ELSE belongs to inner IfStatement.

---

# Parser test — outer ELSE

```ars
if outer:
    if inner:
        value: 1
else:
    value: 2
```

Verify ELSE belongs to outer IfStatement.

---

# Parser test — IF followed directly by top-level statement

Critical:

```ars
if ready:
    value: 1
next: 2
```

Program must contain two statements.

Do not require a leftover NEWLINE after the closing Block DEDENT.

---

# Parser test — IF followed by expression statement

```ars
if ready:
    value: 1
print("done")
```

Program contains IfStatement then ExpressionStatement.

---

# Parser test — IF at EOF

With no final physical newline:

```ars
if ready:
    value: 1
```

must parse successfully.

---

# Parser test — missing condition

```ars
if:
    value: 1
```

must raise ParserError.

---

# Parser test — missing IF COLON

```ars
if ready
    value: 1
```

must fail.

---

# Parser test — missing ELIF condition

Must fail.

---

# Parser test — missing ELIF COLON

Must fail.

---

# Parser test — missing ELSE COLON

Must fail.

---

# Parser test — standalone ELIF

```ars
elif ready:
    value: 1
```

must fail.

---

# Parser test — standalone ELSE

```ars
else:
    value: 1
```

must fail.

---

# Parser test — multiple ELSE

Whole Program must fail.

---

# Parser test — ELIF after ELSE

Whole Program must fail.

---

# Parser test — simple boundary regression

These must STILL fail:

```ars
value: 10 20
```

```ars
print("x") value
```

Do not weaken simple-statement boundary validation.

---

# Parser test — unsupported indexing regression

```ars
values[0]
```

must remain invalid as a complete Statement.

---

# Program integration

Use a realistic source:

```ars
#healthy_code: 200
#critical_code: 500

status: response.code

if status = healthy_code:
    message: "healthy"
    print(message)
elif status >= critical_code:
    message: "critical"
    print(message)
else:
    message: "unknown"
    print(message)

finished: true
```

Verify complete Program statement order:

```text
ConstantDeclaration
ConstantDeclaration
AssignmentStatement
IfStatement
AssignmentStatement
```

No execution occurs.

---

# Lexer → Parser integration

Use real Lexer for all principal IF/ELIF/ELSE tests.

Do not manually fake indentation when real source gives a cleaner integration test.

---

# Existing Block regression

All TASK 028 tests must stay green.

Especially:

```text
parse_block consumes exactly one DEDENT
parse_statement accepts DEDENT as boundary
```

Do not change these semantics.

---

# Existing Program regression

Programs containing no IF must remain unchanged.

---

# Full regression

Run:

```text
python -m pytest
```

All lexer, AST, expression, statement, Program, and Block tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- conditional execution;
- truthiness;
- WARN condition semantics;
- interpreter;
- scopes;
- validator;
- FunctionDeclaration;
- ReturnStatement;
- ForStatement;
- LoopStatement;
- BreakStatement;
- ContinueStatement;
- Collect;
- Except;
- When;
- ternary expressions;
- one-line IF syntax;
- parser recovery.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. IfStatement exists.
2. ElifClause exists.
3. IF parses with full Expression condition.
4. IF requires COLON.
5. IF body uses existing Block parser.
6. zero or more ELIF clauses parse.
7. optional ELSE parses.
8. ELIF order is preserved.
9. ELSE contains Block only.
10. nested IF works through normal parse_statement recursion.
11. standalone ELIF/ELSE fail.
12. multiple ELSE / ELIF-after-ELSE fail at Program level.
13. compound IfStatement is treated as structurally self-delimiting.
14. an IF followed directly by another top-level statement parses correctly after DEDENT consumption.
15. simple-statement NEWLINE/DEDENT/EOF boundary validation remains intact.
16. no condition evaluation occurs.
17. no new runtime/scope behavior exists.
18. functions/loops/except/when remain unsupported.
19. full project test suite passes.
20. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact IfStatement / ElifClause parser and AST functionality.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## AST design

Confirm:

```text
IfStatement
├── condition
├── then_block
├── elif_clauses
└── else_block
```

and ElifClause is a structural Node, not standalone Statement.

## Block reuse

Confirm all branch bodies use the existing parse_block() implementation.

## Compound statement boundary

Explain how IF is self-delimiting after its closing Block DEDENT while simple statement boundary validation remains unchanged.

## Nesting

Confirm nested IF/ELSE works through normal recursive parse_statement()/parse_block() behavior.

## Semantics boundary

Confirm Parser does NOT implement condition evaluation, truthiness, WARN handling, or execution.

## Ambiguities

Report any ARS 0.0.1 ambiguity/conflict regarding:

- ELIF representation;
- empty branch blocks;
- condition type requirements;
- branch separation/newline behavior.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
EXPRESSIONS ✅
SIMPLE STATEMENTS ✅
PROGRAM ✅
BLOCKS ✅
IF / ELIF / ELSE ✅

INTERPRETER ❌
FUNCTIONS ❌
LOOPS ❌
WARN / EXCEPT ❌
```

## Next milestone

`Interpreter: foundation and scopes`

Do not implement it.
