# TASK 026 — Parser: constant declarations

## Goal

Implement ARS constant declaration statements.

Syntax:

```ars
#name: expression
```

Examples:

```ars
#limit: 10
#timeout: 3s
#host: "api.example.com"
#enabled: true
#ports: 1..100 by 2
#fallback: config.timeout ?? 3s
```

This milestone adds:

- `ConstantDeclaration` AST node;
- parser dispatch for `CONSTANT_IDENT`;
- required COLON;
- full expression RHS;
- normal statement-boundary validation.

Do NOT implement constant runtime semantics yet.

Do NOT implement:

- duplicate-constant checks;
- constant reassignment checks;
- scope lookup;
- Program parsing;
- NEWLINE consumption;
- blocks;
- functions;
- `if`;
- interpreter/runtime execution.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- constant/declaration/scope syntax sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- current statement tests
- current AST tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement behavior from later language versions.

---

# Existing statement grammar

The parser currently supports:

```text
IDENT COLON expression
    ↓
AssignmentStatement
```

and:

```text
expression
    ↓
ExpressionStatement
```

Examples:

```ars
value: 10
print("hello")
value = 10
```

Preserve all existing behavior.

---

# New AST node

Add:

```text
ConstantDeclaration
```

deriving from:

```text
Statement
```

Conceptual structure:

```python
ConstantDeclaration(
    line: int,
    column: int,
    name: str,
    value: Expression,
)
```

Example:

```ars
#timeout: 3s
```

becomes:

```text
ConstantDeclaration
├── name = "timeout"
└── value = DurationLiteral("3s")
```

---

# Constant name representation

The lexer already produces:

```python
Token(
    TokenType.CONSTANT_IDENT,
    "timeout",
    line=...,
    column=...,
)
```

for source:

```ars
#timeout
```

Therefore store:

```text
name = "timeout"
```

in ConstantDeclaration.

Do NOT store:

```text
"#timeout"
```

unless the existing lexer contract unexpectedly includes `#` in the token value.

Do not reconstruct the source spelling manually.

Use the token's semantic value.

---

# Source position

ConstantDeclaration begins at the `#`.

The lexer positions CONSTANT_IDENT at the start of the lexical construct.

Therefore:

```ars
#timeout: 3s
^
```

the ConstantDeclaration's:

```text
line
column
```

come directly from the CONSTANT_IDENT token.

Do not use the name characters after `#` as a different starting position.

---

# Exact name preservation

Do not normalize names.

These remain distinct syntactically:

```ars
#limit: 1
#Limit: 2
#LIMIT: 3
```

Store the exact lexer token value.

---

# Parser dispatch

Extend:

```text
parse_statement()
```

conceptually:

```text
if current == CONSTANT_IDENT:
    parse constant declaration

else if current == IDENT and peek == COLON:
    parse assignment

else:
    parse expression statement
```

Check CONSTANT_IDENT before falling back to expression parsing.

CONSTANT_IDENT is not an expression token.

---

# Constant declaration grammar

Grammar for this milestone is exactly:

```text
CONSTANT_IDENT COLON expression
```

Process conceptually:

1. consume CONSTANT_IDENT;
2. require COLON;
3. parse RHS using existing `parse_expression()`;
4. construct ConstantDeclaration;
5. verify statement boundary is NEWLINE or EOF;
6. do NOT consume NEWLINE.

Reuse current ParserError and cursor helpers.

---

# Required COLON

Source:

```ars
#timeout: 3s
```

is valid.

But:

```ars
#timeout 3s
```

must fail at the NUMBER/DURATION token after the name because COLON is required.

Likewise:

```ars
#timeout = 3s
```

must fail at EQ.

Do NOT interpret `=` as declaration syntax.

---

# `#name = value` is NOT equality expression

CONSTANT_IDENT has declaration-only lexical meaning in this grammar.

Therefore:

```ars
#timeout = 3s
```

must NOT become:

```text
ExpressionStatement(
    BinaryExpression(EQUAL, ...)
)
```

because CONSTANT_IDENT is not an Identifier expression.

Raise ParserError requiring COLON.

---

# Full expression RHS

The constant value may be any expression already supported.

Examples:

```ars
#limit: 10
#name: "ARS"
#enabled: true
#timeout: 3s
#usage: 92.5%

#result: 1 + 2 * 3
#healthy: response.code = 200
#selected: config.timeout ?? 3s
#ports: 1..65535
#step_ports: 1..100 by 2
#status: target.ping()
#value: response.data
```

Do not restrict constants to literals.

---

# Parser does not evaluate RHS

Do not attempt to calculate:

```ars
#limit: 5 + 5
```

into:

```text
10
```

AST must retain the expression tree.

---

# Constant versus normal assignment

These must produce different AST node types:

```ars
#limit: 10
```

→

```text
ConstantDeclaration
```

while:

```ars
limit: 10
```

→

```text
AssignmentStatement
```

The only syntactic difference is the leading `#`, already preserved lexically through CONSTANT_IDENT.

---

# Constant references

ARS constant declaration:

```ars
#timeout: 3s
```

is later referenced as:

```ars
timeout
```

without `#`.

Therefore this source:

```ars
value: timeout
```

uses ordinary:

```text
IDENT("timeout")
```

on the RHS.

Do NOT create:

```text
ConstantReferenceExpression
```

or special constant lookup syntax.

A constant reference is syntactically an Identifier.

The future scope/validator/interpreter decides whether that identifier resolves to a constant.

---

# No CONSTANT_IDENT expression

This remains invalid as an expression:

```ars
value: #timeout
```

because `#timeout` is declaration syntax, not reference syntax.

If parser encounters CONSTANT_IDENT while parsing the RHS expression, it must raise ParserError through existing primary-expression behavior.

Do not convert it to Identifier.

---

# No constant runtime semantics

This task does NOT determine:

- whether constants are global or local;
- whether constants may exist inside functions;
- whether redeclaration is allowed;
- whether shadowing is allowed;
- whether assignment to a constant is allowed;
- when RHS is evaluated;
- whether constant RHS must be pure.

Those belong to validator/interpreter/scope milestones.

Parser only records declaration syntax.

---

# No duplicate checking

These two statements may each parse independently:

```ars
#limit: 10
#limit: 20
```

TASK 026 does not parse a Program and does not check declaration collisions.

Do not add symbol tables to Parser.

---

# No reassignment checking

Likewise parser does not reject, based on prior context:

```ars
#limit: 10
limit: 20
```

The two statements have valid independent syntax.

A later semantic stage determines whether the second statement illegally modifies a constant.

---

# Missing RHS at EOF

Source:

```ars
#timeout:
```

must fail at EOF.

Do not synthesize NullLiteral or None.

---

# Missing RHS at NEWLINE

Physical source:

```ars
#timeout:
next: 10
```

must fail at NEWLINE.

Do not continue declaration RHS onto the next physical line.

---

# Missing COLON at EOF

Source:

```ars
#timeout
```

must raise ParserError at EOF while expecting COLON.

---

# Wrong separator

Source:

```ars
#timeout = 3s
```

must raise ParserError at EQ.

---

# Trailing unsupported syntax

Statement-boundary validation introduced in TASK 025 remains required.

Example:

```ars
#limit: 10 20
```

must fail at the second NUMBER.

Do not return a successful ConstantDeclaration with unconsumed syntax.

---

# Chained COLON

Source:

```ars
#a: b: c
```

must fail.

Process:

```text
#a:
  RHS → Identifier("b")
  current → COLON
  boundary validation → ParserError
```

Do not create nested declaration/assignment semantics.

---

# Member declaration target unsupported

Only CONSTANT_IDENT may declare a constant.

Do NOT introduce syntax such as:

```ars
#config.timeout: 3s
```

as a member constant declaration.

The lexer/parser contract does not define that form here.

---

# `#` remains declaration prefix

Do not create a standalone HASH AST node or parser operator.

Lexer already owns the lexical combination:

```text
# + identifier
    ↓
CONSTANT_IDENT
```

Parser receives the combined token.

---

# Keyword-shaped constant names

The lexer currently treats an immediate valid identifier after `#` as a CONSTANT_IDENT according to its established lexical contract.

Therefore if existing lexer behavior allows something like:

```ars
#if: 10
```

and emits:

```text
CONSTANT_IDENT("if")
```

the parser should not independently run keyword classification again.

Use the token contract.

Do not second-guess lexer classification.

If the ARS specification explicitly forbids keyword-shaped constant names and the lexer currently allows them, report that inconsistency instead of adding ad-hoc parser checks.

---

# Statement boundaries

After a successful ConstantDeclaration, the current token must be:

```text
NEWLINE
```

or:

```text
EOF
```

Use the same statement-boundary policy already implemented for AssignmentStatement / ExpressionStatement.

Do NOT consume NEWLINE.

---

# Example with NEWLINE

Source:

```ars
#limit: 10
value: 5
```

Calling `parse_statement()` once at the beginning must:

1. return ConstantDeclaration("limit", ...);
2. leave NEWLINE current;
3. NOT parse `value: 5`.

Program parsing is still a later milestone.

---

# EOF-terminated declaration

Source with no trailing newline:

```ars
#limit: 10
```

must parse successfully and leave EOF current.

---

# ExpressionStatement regression

These remain ExpressionStatement:

```ars
print("hello")
target.ping()
value = 10
1 + 2
```

Do not let CONSTANT_IDENT support alter ordinary statement dispatch.

---

# AssignmentStatement regression

These remain AssignmentStatement:

```ars
value: 10
timeout: config.timeout ?? 3s
ports: 1..10
```

---

# Constant declaration is not AssignmentStatement

Do NOT subclass ConstantDeclaration from AssignmentStatement.

Both may share similar fields, but they have distinct ARS semantics.

Preferred hierarchy:

```text
Statement
├── AssignmentStatement
├── ConstantDeclaration
└── ExpressionStatement
```

Do not encode:

```text
is_constant: bool
```

inside AssignmentStatement instead.

A distinct AST node makes semantic handling explicit.

---

# Why no `is_constant` flag

Avoid a generic AST such as:

```python
AssignmentStatement(
    name="timeout",
    value=...,
    is_constant=True,
)
```

ARS source explicitly distinguishes declarations with `#`.

Using a separate node gives future validator/interpreter clean dispatch and avoids boolean mode fields.

---

# AST immutability

Follow existing frozen/value-object conventions.

ConstantDeclaration contains passive syntax data only.

No mutation/execution APIs.

---

# AST independence

Do NOT store:

```text
Token
TokenType
Lexer
Parser
scope
symbol table
runtime value
```

inside ConstantDeclaration.

---

# Tests

Add focused tests, preferably:

```text
tests/ast/test_constant_declaration.py
tests/parser/test_constant_declarations.py
```

or equivalent current organization.

Do not remove existing statement tests.

---

# AST test — hierarchy

Verify ConstantDeclaration is:

```text
Statement
Node
```

and not Expression.

---

# AST test — fields

Construct directly and verify:

```text
line
column
name
value
```

---

# AST test — equality

Equivalent ConstantDeclaration nodes compare equal according to current AST semantics.

---

# AST test — immutability

Preserve frozen AST behavior.

---

# Parser test — simple constant

```ars
#limit: 10
```

must return ConstantDeclaration.

---

# Parser test — duration

```ars
#timeout: 3s
```

---

# Parser test — string

```ars
#host: "api.example.com"
```

---

# Parser test — boolean

```ars
#enabled: true
```

---

# Parser test — percentage

```ars
#threshold: 92.5%
```

---

# Parser test — arithmetic RHS

```ars
#limit: 5 * 2 + 1
```

must preserve expression precedence.

---

# Parser test — member/call RHS

```ars
#status: target.status()
```

must parse.

---

# Parser test — range RHS

```ars
#ports: 1..65535
```

---

# Parser test — stepped range RHS

```ars
#ports: 1..100 by 2
```

---

# Parser test — null coalescing RHS

```ars
#timeout: config.timeout ?? 3s
```

---

# Parser test — comparison RHS

```ars
#healthy: response.code = 200
```

must store BinaryExpression(EQUAL) as value.

---

# Parser test — name excludes `#`

For:

```ars
#timeout: 3s
```

verify:

```text
declaration.name == "timeout"
```

according to the established CONSTANT_IDENT lexer contract.

---

# Parser test — position starts at `#`

Use a nontrivial line/column and verify ConstantDeclaration uses the CONSTANT_IDENT position.

---

# Parser test — name case preservation

Test:

```ars
#limit: 1
#Limit: 1
#LIMIT: 1
```

independently and verify exact names.

---

# Parser test — constant versus assignment

Compare:

```ars
#limit: 10
```

with:

```ars
limit: 10
```

The first must be ConstantDeclaration.

The second must be AssignmentStatement.

---

# Parser test — equality remains expression statement

```ars
limit = 10
```

must remain:

```text
ExpressionStatement(BinaryExpression(EQUAL))
```

---

# Parser test — wrong separator

```ars
#limit = 10
```

must raise ParserError.

---

# Parser test — missing colon EOF

```ars
#limit
```

must raise ParserError.

---

# Parser test — missing RHS EOF

```ars
#limit:
```

must raise ParserError.

---

# Parser test — missing RHS NEWLINE

Physical:

```ars
#limit:
value: 10
```

must fail at NEWLINE.

---

# Parser test — declaration reference syntax

Given:

```ars
value: limit
```

RHS must remain ordinary Identifier("limit").

No ConstantReferenceExpression.

---

# Parser test — CONSTANT_IDENT invalid on RHS

```ars
value: #limit
```

must fail during expression parsing.

---

# Parser test — trailing syntax

```ars
#limit: 10 20
```

must fail statement-boundary validation.

---

# Parser test — chained colon

```ars
#a: b: c
```

must fail.

---

# Parser test — NEWLINE remains current

Source:

```ars
#limit: 10
value: 5
```

After one call to parse_statement:

```text
current == NEWLINE
```

---

# Parser test — EOF termination

A constant declaration without a final physical newline must parse and leave EOF current.

---

# Keyword-shaped constant regression

If current lexer tests already establish that:

```ars
#if: 10
```

lexes as CONSTANT_IDENT("if"), add a parser regression showing Parser obeys that token contract.

Do NOT create a new lexical policy inside Parser.

If specification forbids it, report the discrepancy.

---

# Real Lexer → Parser → AST integration

Use real source for representative cases:

```ars
#limit: 10
#timeout: 3s
#host: "api.example.com"
#ports: 1..100 by 2
#healthy: response.code = 200
#fallback: config.timeout ?? 3s
```

Verify:

```text
SOURCE
 ↓
LEXER
 ↓
CONSTANT_IDENT COLON ...
 ↓
parse_statement()
 ↓
ConstantDeclaration
```

---

# Existing statement regression

All TASK 025 tests remain green.

Especially:

```ars
value: 10
```

must remain AssignmentStatement,

and:

```ars
value = 10
```

must remain ExpressionStatement.

---

# Full regression

Run:

```text
python -m pytest
```

All lexer, AST, expression, and statement tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- Program;
- parse_program();
- statement lists;
- NEWLINE consumption;
- blank-line skipping;
- INDENT/DEDENT blocks;
- symbol tables;
- constant lookup;
- constant immutability enforcement;
- duplicate declarations;
- shadowing rules;
- member assignment;
- if;
- func;
- return;
- for;
- loop;
- break;
- continue;
- collect;
- except;
- when;
- validator;
- interpreter;
- runtime execution.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. ConstantDeclaration exists.
2. it derives from Statement.
3. `CONSTANT_IDENT COLON expression` parses.
4. name comes from the CONSTANT_IDENT semantic value.
5. the leading `#` is not stored in the name.
6. full existing expression grammar is allowed on RHS.
7. constant declaration is distinct from AssignmentStatement.
8. constant declaration is distinct from ExpressionStatement.
9. `#name = value` is rejected.
10. `name = value` remains equality expression statement.
11. constant references remain ordinary Identifier expressions.
12. CONSTANT_IDENT is not accepted as an expression.
13. statement-boundary validation remains active.
14. NEWLINE remains unconsumed.
15. no scope/immutability semantics are implemented.
16. Program parsing remains unimplemented.
17. blocks remain unimplemented.
18. full project test suite passes.
19. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact ConstantDeclaration AST/parser functionality.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Syntax distinction

Confirm all three:

```ars
#limit: 10
limit: 10
limit = 10
```

produce distinct intended AST categories.

## Constant references

Confirm references use normal Identifier without `#`.

## Semantics boundary

Confirm parser does NOT implement:

- immutability;
- duplicate checks;
- symbol lookup;
- reassignment validation.

## Statement boundary

Confirm NEWLINE/EOF validation remains and NEWLINE is not consumed.

## Ambiguities

Report any ARS 0.0.1 ambiguity/conflict regarding:

- keyword-shaped constant names;
- constant scope;
- redeclaration;
- whether constant RHS has restrictions.

Do not invent semantic behavior.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
EXPRESSION PARSER ✅

STATEMENT PARSER
├── assignment ✅
├── constant declaration ✅
└── expression statement ✅

PROGRAM / NEWLINES ❌
BLOCKS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: Program and NEWLINE handling`

Do not implement it.
