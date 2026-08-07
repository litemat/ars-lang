# TASK 025 — Parser: assignment and expression statements

## Goal

Implement the first ARS statement grammar.

This milestone adds:

1. simple variable assignment statements:

```ars
name: expression
```

2. expression statements:

```ars
expression
```

Examples:

```ars
value: 10
result: value * 2
timeout: config.timeout ?? 3s

print("hello")
target.ping()
```

This task implements parsing of ONE statement at the current parser position.

It does NOT implement:

- Program parsing;
- automatic NEWLINE consumption;
- blank-line handling;
- INDENT/DEDENT blocks;
- constant declarations;
- `if`;
- functions;
- `return`;
- loops;
- interpreter execution.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- statement/assignment sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- all current AST/parser tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement ARS 0.0.2 / 0.0.3 features.

---

# Existing parser status

Expression parsing is now available for:

```text
primary
grouping
postfix call/member
unary
arithmetic
range
comparison
logical
null coalescing
```

Preserve all existing expression behavior.

This task builds the first statement layer ABOVE expression parsing.

---

# New AST nodes

Add:

```text
AssignmentStatement
ExpressionStatement
```

Both derive from the existing:

```text
Statement
```

base class.

Do NOT make them Expressions.

---

# AssignmentStatement

Implement conceptually:

```python
AssignmentStatement(
    line: int,
    column: int,
    name: str,
    value: Expression,
)
```

Example:

```ars
value: 10
```

becomes:

```text
AssignmentStatement
├── name = "value"
└── value = NumberLiteral(10)
```

---

# Assignment target representation

For this milestone an assignment target is a simple ARS identifier name.

Store:

```text
name: str
```

rather than treating the binding target as an evaluated Identifier expression.

This distinguishes:

```ars
value: expression
```

where `value` introduces/updates a binding,

from:

```ars
value
```

where `value` is an Identifier expression lookup.

Do NOT introduce:

```text
LValue
AssignmentTarget
BindingPattern
```

yet.

---

# Assignment source position

AssignmentStatement begins at the assigned identifier.

Example:

```ars
value: 10
```

if `value` starts at:

```text
line 1, column 1
```

the AssignmentStatement also starts there.

Preserve exact case:

```ars
value: 1
Value: 2
VALUE: 3
```

remain distinct names.

Do not normalize identifiers.

---

# Assignment syntax

Simple assignment syntax for TASK 025 is exactly:

```text
IDENT COLON expression
```

Examples:

```ars
value: 10
name: "ars"
enabled: true
timeout: 3s
usage: 92.5%
result: a + b * 2
selected: value ?? fallback
ports: 1..10
status: response.code
```

The right side may be any currently supported Expression.

---

# IMPORTANT: `:` versus `=`

ARS deliberately uses:

```ars
value: 10
```

for assignment/binding,

and:

```ars
value = 10
```

for equality comparison.

Therefore:

```ars
value: 10
```

must become:

```text
AssignmentStatement
```

while:

```ars
value = 10
```

must become:

```text
ExpressionStatement
└── BinaryExpression(EQUAL)
```

Do NOT treat `=` as assignment.

Do NOT introduce `==`.

---

# Assignment detection

Use token lookahead.

Conceptually:

```text
current == IDENT
peek() == COLON
```

means the statement is a simple AssignmentStatement.

Do not parse an arbitrary expression first and then attempt to reinterpret it as an assignment target.

The grammar is intentionally explicit.

---

# Assignment target is IDENT only

For TASK 025 support only:

```ars
name: value
```

Do NOT implement:

```ars
response.code: 200
```

as member assignment.

Do NOT implement:

```ars
factory(): value
```

or:

```ars
(thing): value
```

as assignments.

Do NOT introduce generalized l-values.

If the authoritative 0.0.1 specification explicitly requires assignable members, report that as an ambiguity/conflict rather than silently broadening this milestone.

---

# Constant declarations remain separate

Source:

```ars
#timeout: 3s
```

uses:

```text
CONSTANT_IDENT
```

and does NOT belong to AssignmentStatement.

Do NOT treat it as:

```text
AssignmentStatement(name="timeout", ...)
```

TASK 026 will introduce a dedicated:

```text
ConstantDeclaration
```

AST node and parser branch.

For TASK 025, CONSTANT_IDENT at statement start remains unsupported and should produce ParserError.

---

# ExpressionStatement

Add:

```text
ExpressionStatement
```

conceptually:

```python
ExpressionStatement(
    line: int,
    column: int,
    expression: Expression,
)
```

Examples:

```ars
print("hello")
target.ping()
1 + 2
value = 10
```

all may be syntactically represented as ExpressionStatement.

---

# ExpressionStatement position

Use:

```text
expression.line
expression.column
```

for the statement position.

Example:

```ars
print("hello")
```

ExpressionStatement starts at `print`.

---

# Why allow arbitrary expression statements

Parser is responsible for syntax, not whether an expression has useful side effects.

Therefore even:

```ars
1 + 2
```

may parse as:

```text
ExpressionStatement(
    BinaryExpression(ADD, ...)
)
```

A future validator may decide whether useless pure-expression statements should be rejected or warned about.

Do not add effect analysis to Parser.

---

# parse_statement()

Add a parser method conceptually equivalent to:

```python
parse_statement() -> Statement
```

This becomes the statement-level parser entry point.

TASK 025 does NOT add:

```text
parse_program()
```

yet.

---

# Statement dispatch

Conceptually:

```text
parse_statement
    ↓
if current == IDENT and peek == COLON:
    parse AssignmentStatement
else:
    parse ExpressionStatement
```

Later milestones will extend this dispatcher with branches for:

```text
CONSTANT_IDENT
IF
FUNC
RETURN
FOR
LOOP
BREAK
CONTINUE
...
```

Do not add those branches now.

---

# Assignment parsing

Conceptually:

```text
consume IDENT
consume COLON
parse_expression()
construct AssignmentStatement
```

Use existing cursor helpers and ParserError infrastructure.

Do not manually duplicate token traversal.

---

# Assignment RHS

The RHS is a complete currently supported expression.

Examples:

```ars
value: 1 + 2 * 3
```

```ars
enabled: a = b or ready
```

```ars
timeout: config.timeout ?? 3s
```

```ars
ports: 1..100 by 2
```

```ars
state: target.status()
```

All should parse using the already completed expression parser.

---

# Empty assignment RHS

Source:

```ars
value:
```

must fail.

If EOF follows COLON:

```text
ParserError at EOF
```

If NEWLINE follows COLON:

```text
ParserError at NEWLINE
```

Do not create an assignment with:

```text
value=None
```

Do not synthesize NullLiteral.

---

# NEWLINE is a statement boundary

TASK 025 does NOT consume NEWLINE.

After successfully parsing a statement from:

```ars
value: 10
```

with token stream:

```text
IDENT COLON NUMBER NEWLINE EOF
```

`parse_statement()` must leave:

```text
NEWLINE
```

as current.

NEWLINE consumption belongs to Program/statement-list parsing in a later milestone.

---

# EOF is also a statement boundary

Source with no trailing newline:

```ars
value: 10
```

may end:

```text
IDENT COLON NUMBER EOF
```

This is a valid single statement.

After parsing:

```text
current == EOF
```

---

# Statement boundary validation

Although TASK 025 does not consume NEWLINE/EOF, a successfully parsed statement must end at a valid statement boundary.

For this milestone valid boundaries are:

```text
NEWLINE
EOF
```

After parsing the statement contents, if current is another token, raise ParserError.

This prevents partial expressions from being silently accepted as complete statements.

---

# Why statement boundary validation matters

Expression parsing intentionally allows partial parsing so that larger grammar constructs can compose.

For example:

```ars
values[0]
```

currently parses expression:

```text
Identifier("values")
```

and leaves:

```text
LBRACKET
```

because indexing is unsupported.

At statement level this must NOT silently become a valid:

```text
ExpressionStatement(Identifier("values"))
```

with unconsumed `[0]`.

Instead:

```text
parse_statement()
```

should report unexpected trailing syntax at LBRACKET.

---

# Assignment boundary validation

Likewise:

```ars
value: 10 20
```

must fail because after parsing RHS `10`, the next NUMBER is not NEWLINE/EOF.

Do not silently accept the first part.

---

# Unsupported generalized assignment

Example:

```ars
response.code: 200
```

Current expression parsing can consume:

```text
response.code
```

and then encounter COLON.

Since member assignments are not supported by TASK 025, `parse_statement()` must fail at COLON.

Do not return ExpressionStatement(response.code) while leaving COLON behind.

---

# Unsupported chained colon

Source:

```ars
a: b: c
```

must fail.

Process:

1. recognize assignment `a:`;
2. RHS parser reads Identifier `b`;
3. current becomes COLON;
4. statement-boundary validation rejects it.

Do not create nested assignments.

Colon is not an expression operator.

---

# Expression equality statement

Source:

```ars
value = 10
```

must parse the full equality expression because EQ is already a supported infix operator.

Then wrap it:

```text
ExpressionStatement
└── BinaryExpression(EQUAL)
```

Current must end at NEWLINE or EOF.

---

# Function call statement

Critical case:

```ars
print("hello")
```

must become:

```text
ExpressionStatement
└── CallExpression
    ├── callee = Identifier("print")
    └── arguments = ("hello",)
```

No special PrintStatement.

`print` is just an ordinary call at Parser level.

---

# Member call statement

Example:

```ars
target.ping()
```

must become:

```text
ExpressionStatement
└── CallExpression
    └── MemberExpression(...)
```

Do not create MethodCallStatement.

---

# Network-shaped expression statement

Now this realistic ARS-shaped syntax can be represented as one statement:

```ars
target.tcp(443).open()
```

The statement layer simply wraps the existing expression AST.

Do not introduce network semantics.

---

# Expression statement with null coalescing

This may parse syntactically:

```ars
config.timeout ?? 3s
```

as an ExpressionStatement wrapping NullCoalesceExpression.

Parser does not decide whether that has useful side effects.

---

# Assignment with call RHS

Example:

```ars
result: target.ping()
```

must parse as AssignmentStatement whose value is CallExpression.

---

# Assignment with member RHS

Example:

```ars
status: response.code
```

must parse.

---

# Assignment with range RHS

Example:

```ars
ports: 1..65535
```

must parse.

---

# Assignment with range step

```ars
ports: 1..100 by 2
```

must parse.

---

# Assignment with comparison RHS

Example:

```ars
healthy: status = 200
```

This is syntactically:

```text
AssignmentStatement
├── name = "healthy"
└── value = BinaryExpression(EQUAL)
```

Do not confuse the inner `=` with assignment.

---

# Assignment with logical RHS

```ars
healthy: ready and connected
```

must parse normally.

---

# Assignment with unary RHS

```ars
disabled: not enabled
```

must parse normally.

---

# Assignment with grouped RHS

```ars
result: (1 + 2) * 3
```

must parse normally.

---

# No implicit declaration semantics in Parser

Whether:

```ars
value: 10
```

creates a new variable or replaces an existing variable is NOT parser responsibility.

Parser only produces AssignmentStatement.

Scope semantics belong to the interpreter/validator.

---

# No mutability/constant checks

Parser does not know whether:

```ars
timeout: 10
```

attempts to overwrite a constant.

Do not perform scope lookup.

Constant rules will be enforced later.

---

# Empty statement

Calling `parse_statement()` when current is:

```text
NEWLINE
```

must NOT silently skip the newline.

TASK 027 Program parsing will own blank/newline handling.

For TASK 025, NEWLINE is not itself a Statement.

Raise ParserError if parse_statement is explicitly called at NEWLINE.

---

# EOF is not a statement

Likewise, calling:

```python
parse_statement()
```

while already at EOF must raise ParserError rather than returning:

```text
None
EmptyStatement
```

Program parsing will determine that EOF means no more statements.

---

# INDENT/DEDENT are not statements

Calling parse_statement at:

```text
INDENT
DEDENT
```

must fail.

Block parsing will own these tokens later.

Do not skip them automatically.

---

# Keywords remain unsupported statement starts

For TASK 025 these remain unsupported:

```text
IF
ELIF
ELSE
FUNC
RETURN
FOR
LOOP
BREAK
CONTINUE
COLLECT
EXCEPT
WHEN
```

Do not accidentally turn them into expression statements.

Their primary parsing already fails, and that is correct until their statement milestones.

---

# Constant declaration remains unsupported

Again:

```ars
#timeout: 3s
```

must not parse as AssignmentStatement.

TASK 026 handles it.

---

# Named/system flags remain unsupported

Do not implement statements or expressions beginning:

```ars
.timeout: 2s
.critical
```

Leading DOT remains unsupported without a member receiver.

---

# No statement terminator token consumption

Do NOT consume:

```text
NEWLINE
EOF
```

as part of AssignmentStatement or ExpressionStatement.

EOF cannot really be consumed past itself anyway; maintain current cursor behavior.

The future statement-list parser needs ownership of separators.

---

# No semicolon support

Do not introduce:

```ars
a: 1; b: 2
```

ARS currently uses NEWLINE/indentation structure.

No SEMICOLON token exists.

---

# AST immutability

Follow current AST conventions.

AssignmentStatement and ExpressionStatement should be immutable value objects if the rest of AST is frozen.

No execution methods.

---

# AST independence

Do NOT store:

```text
Token
TokenType
Parser
Lexer
scope
runtime value
```

inside statements.

AssignmentStatement stores syntax data only.

---

# Tests

Add focused tests, preferably:

```text
tests/ast/test_statement_foundation.py
tests/parser/test_assignment_expression_statements.py
```

or equivalent current organization.

Do not remove any expression tests.

---

# AST tests — AssignmentStatement

Verify:

- subclass of Statement/Node;
- exact name retained;
- value retained;
- source position retained;
- structural equality;
- immutability.

---

# AST tests — ExpressionStatement

Verify:

- subclass of Statement/Node;
- expression retained;
- source position retained;
- structural equality;
- immutability.

---

# Parser test — simple assignment

```ars
value: 10
```

must return AssignmentStatement.

---

# Parser test — string assignment

```ars
name: "ARS"
```

---

# Parser test — boolean assignment

```ars
enabled: true
```

---

# Parser test — duration assignment

```ars
timeout: 3s
```

---

# Parser test — percentage assignment

```ars
usage: 92.5%
```

---

# Parser test — arithmetic RHS

```ars
result: 1 + 2 * 3
```

must preserve arithmetic AST precedence.

---

# Parser test — call RHS

```ars
result: target.ping()
```

---

# Parser test — member RHS

```ars
status: response.code
```

---

# Parser test — range RHS

```ars
ports: 1..65535
```

---

# Parser test — coalescing RHS

```ars
timeout: config.timeout ?? 3s
```

---

# Parser test — comparison RHS

```ars
healthy: status = 200
```

must be AssignmentStatement containing BinaryExpression(EQUAL).

---

# Parser test — exact assignment name

Check case preservation for:

```ars
value: 1
Value: 1
VALUE: 1
```

---

# Parser test — expression statement call

```ars
print("hello")
```

must return ExpressionStatement.

---

# Parser test — member call expression statement

```ars
target.ping()
```

---

# Parser test — chained postfix expression statement

```ars
target.tcp(443).open()
```

---

# Parser test — arbitrary pure expression statement

```ars
1 + 2
```

may parse syntactically as ExpressionStatement.

No effect validation.

---

# Parser test — equality is not assignment

Critical test:

```ars
value = 10
```

must produce:

```text
ExpressionStatement
└── BinaryExpression(EQUAL)
```

NOT AssignmentStatement.

---

# Parser test — colon assignment versus equality

Compare AST categories for:

```ars
value: 10
```

and:

```ars
value = 10
```

They must be unambiguously different.

---

# Parser test — NEWLINE remains current

Use real source:

```ars
value: 10
next: 20
```

Call parse_statement ONCE.

After first statement, current must be NEWLINE.

Do not parse the second statement in this task.

---

# Parser test — expression statement NEWLINE remains current

Same principle for:

```ars
print("hello")
next
```

After one parse_statement call, current is NEWLINE.

---

# Parser test — EOF boundary

Source with no final newline:

```ars
value: 10
```

must parse successfully and leave EOF current.

---

# Parser test — missing assignment RHS EOF

```ars
value:
```

with EOF must raise ParserError.

---

# Parser test — missing assignment RHS NEWLINE

Physical:

```ars
value:
next
```

must fail at NEWLINE.

Do not continue RHS onto the next physical statement.

---

# Parser test — malformed trailing expression

```ars
value: 10 20
```

must fail at the second NUMBER because it is not a statement boundary.

---

# Parser test — member assignment unsupported

```ars
response.code: 200
```

must raise ParserError at COLON.

Do not create generalized assignment.

---

# Parser test — chained colon unsupported

```ars
a: b: c
```

must fail.

---

# Parser test — indexing cannot hide trailing syntax

```ars
values[0]
```

must NOT become a successful ExpressionStatement while LBRACKET remains.

parse_statement must reject the unsupported trailing syntax.

---

# Parser test — CONSTANT_IDENT unsupported

```ars
#timeout: 3s
```

must raise ParserError in TASK 025.

Do not implement TASK 026 early.

---

# Parser test — NEWLINE is not a statement

Calling parse_statement with NEWLINE current must raise ParserError.

---

# Parser test — EOF is not a statement

Calling parse_statement at EOF must raise ParserError.

---

# Parser test — INDENT/DEDENT are not statements

Verify both are rejected as direct statement starts.

---

# Keyword statements not implemented

At minimum verify one or more:

```ars
if
func
return
```

do not accidentally become ExpressionStatement.

---

# Real Lexer → Parser → AST integration

Use actual Lexer input for representative cases:

```ars
value: 10
result: value * 2
timeout: config.timeout ?? 3s
ports: 1..100 by 2
healthy: response.code = 200
print("hello")
target.ping()
target.tcp(443).open()
value = 10
```

Verify:

```text
SOURCE
 ↓
LEXER
 ↓
TOKENS
 ↓
parse_statement()
 ↓
AssignmentStatement / ExpressionStatement
```

---

# Existing expression regression

All completed expression parser tests must stay green.

`parse_expression()` remains usable independently and keeps its previous partial-expression behavior.

Do NOT make `parse_expression()` itself require NEWLINE/EOF.

Statement boundary validation belongs only to `parse_statement()`.

This distinction is important.

---

# Full regression

Run:

```text
python -m pytest
```

All lexer, AST, cursor, expression, postfix, range, coalescing, comparison, arithmetic, and unary tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- ConstantDeclaration;
- Program;
- parse_program();
- statement lists;
- automatic NEWLINE skipping;
- blank lines;
- INDENT/DEDENT blocks;
- member assignment;
- indexing;
- lists;
- function declarations;
- return;
- if;
- elif;
- else;
- for;
- loop;
- break;
- continue;
- collect;
- except;
- when;
- validator;
- scope semantics;
- interpreter;
- runtime execution;
- built-in print execution.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. AssignmentStatement exists.
2. ExpressionStatement exists.
3. both derive from Statement.
4. `IDENT COLON expression` parses as AssignmentStatement.
5. assignment target is a simple identifier name only.
6. complete current expression grammar may appear on assignment RHS.
7. arbitrary expressions can become ExpressionStatement.
8. `=` remains equality, not assignment.
9. `value = 10` becomes ExpressionStatement.
10. `value: 10` becomes AssignmentStatement.
11. statement parsing validates NEWLINE/EOF boundary.
12. parse_statement does not consume NEWLINE.
13. EOF-terminated statements work.
14. malformed trailing tokens are rejected.
15. CONSTANT_IDENT remains unsupported.
16. member assignment remains unsupported.
17. Program parsing remains unimplemented.
18. blocks remain unimplemented.
19. full test suite passes.
20. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact statement AST/parser functionality added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Statement grammar

Confirm:

```text
IDENT COLON expression
```

maps to AssignmentStatement.

Confirm all other currently valid expressions may map to ExpressionStatement.

## `:` versus `=`

Explicitly confirm:

```ars
value: 10
```

is AssignmentStatement,

while:

```ars
value = 10
```

is equality inside ExpressionStatement.

## Statement boundaries

Confirm parse_statement validates NEWLINE/EOF but does not consume NEWLINE.

## Semantics boundary

Confirm parser does NOT implement:

- declaration/update semantics;
- scope lookup;
- effect validation;
- execution.

## Unsupported syntax

Confirm:

- ConstantDeclaration not implemented;
- member assignment not implemented;
- Program not implemented;
- blocks not implemented.

## Ambiguities

Report any ARS 0.0.1 ambiguity regarding:

- whether all expressions may be expression statements;
- whether assignment targets may ever be member expressions;
- whether `:` represents declaration, reassignment, or both semantically.

Do not invent semantic answers in Parser.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅

EXPRESSION PARSER ✅

STATEMENT PARSER
├── assignment ✅
└── expression statement ✅

CONSTANT DECLARATION ❌
PROGRAM / NEWLINES ❌
BLOCKS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: constant declarations`

Do not implement it.
