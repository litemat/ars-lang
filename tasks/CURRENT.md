# TASK 024 — Parser: postfix calls and member access

## Goal

Implement postfix expression parsing for ARS 0.0.1.

This milestone adds:

```ars
function(...)
object.member
object.method(...)
```

and arbitrary postfix chaining such as:

```ars
print("hello")
target.ping()
target.tcp(443).open()
factory()(value)
(config).timeout
```

This is the final major expression-parser milestone before statement parsing begins.

Implement:

- `CallExpression`;
- `MemberExpression`;
- zero-argument calls;
- one or more positional expression arguments;
- chained calls;
- chained member access;
- call/member combinations;
- postfix precedence above unary and all infix operators.

Do NOT implement:

- indexing;
- list literals;
- named/system flags such as `.timeout: 2s`;
- keyword arguments;
- assignment statements;
- Program parsing;
- blocks;
- function declarations;
- interpreter/runtime behavior.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- call/member/postfix/expression sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- all current expression/parser tests
- current AST tests

Current implementation target remains:

```text
ARS 0.0.1
```

If the authoritative specification explicitly conflicts with a syntax decision below, report the conflict rather than silently inventing alternative behavior.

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

ranges:
    ..
    .. by ...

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

# New AST nodes

Add:

```text
MemberExpression
CallExpression
```

to:

```text
ars/ast.py
```

Both derive from:

```text
Expression
```

Do NOT introduce:

```text
MethodCallExpression
FunctionCallExpression
PropertyAccessExpression
PostfixExpression
```

unless the existing AST architecture absolutely requires them.

Composition of MemberExpression and CallExpression is sufficient.

---

# MemberExpression

Conceptual fields:

```python
line: int
column: int
object: Expression
member: str
```

Example:

```ars
response.data
```

becomes:

```text
MemberExpression
├── object = Identifier("response")
└── member = "data"
```

---

# MemberExpression source position

The entire member expression begins where its object begins.

Example:

```ars
response.data
```

MemberExpression starts at the `r` in `response`.

Example:

```ars
-target.value
```

the MemberExpression representing `target.value` starts at `target`, while the surrounding UnaryExpression starts at `-`.

Example:

```ars
(foo).bar
```

MemberExpression starts where the underlying `foo` expression begins.

Use:

```text
object.line
object.column
```

Do not use the DOT position.

---

# Member name

After:

```text
DOT
```

require:

```text
IDENT
```

for this milestone.

Example:

```ars
response.data
```

stores:

```python
member="data"
```

Do not store the IDENT Token.

Do not normalize case.

These remain distinct:

```ars
response.data
response.Data
response.DATA
```

---

# Reserved words after DOT

Do NOT automatically convert arbitrary keyword tokens into member identifiers.

If:

```ars
object.if
```

lexes with `IF` rather than IDENT, do not silently reinterpret it as a member name unless the authoritative ARS 0.0.1 specification explicitly permits keyword-named members.

For this task, member syntax expects IDENT.

---

# CallExpression

Conceptual fields:

```python
line: int
column: int
callee: Expression
arguments: tuple[Expression, ...]
```

Example:

```ars
print("hello")
```

becomes:

```text
CallExpression
├── callee = Identifier("print")
└── arguments
    └── StringLiteral("hello")
```

---

# CallExpression source position

A call begins where its callee begins.

Example:

```ars
print("hello")
```

CallExpression begins at `print`.

Example:

```ars
target.ping()
```

CallExpression begins at `target`, because its callee MemberExpression begins at `target`.

Use:

```text
callee.line
callee.column
```

Do not use LPAREN as the whole call position.

---

# Arguments are immutable

Follow the existing AST design.

Preferred:

```python
arguments: tuple[Expression, ...]
```

Do not store a mutable shared list.

Zero arguments:

```ars
ping()
```

becomes:

```python
arguments=()
```

---

# AST independence

Neither new AST node may store:

```text
Token
TokenType
Parser
Lexer
runtime callables
Python attribute objects
Python function objects
```

The AST remains ARS-owned passive syntax data.

---

# No execution behavior

Do NOT add:

```python
call()
invoke()
evaluate()
execute()
getattr()
```

methods to AST nodes.

Parser builds syntax only.

The future interpreter will determine:

- how names resolve;
- how members resolve;
- which objects are callable;
- argument semantics;
- runtime failures.

---

# Postfix grammar

Postfix operators apply after the initial prefix/primary/grouping expression.

Conceptually:

```text
parse prefix expression
        ↓
expression
        ↓
while postfix syntax follows:
    "(" arguments? ")"   → CallExpression
    "." IDENT            → MemberExpression
        ↓
repeat
```

This repetition is essential.

---

# Postfix precedence

Postfix syntax binds tighter than unary and every current infix operator.

Effective precedence:

```text
postfix call/member

unary

* / %

+ -

..

= != < <= > >= is in

and

or

??
```

Postfix is now the tightest expression syntax.

---

# Why postfix must bind tighter than unary

Source:

```ars
-target.value
```

must parse conceptually as:

```text
UnaryExpression(MINUS)
└── MemberExpression
    ├── target
    └── "value"
```

NOT:

```text
MemberExpression
├── UnaryExpression(MINUS, target)
└── "value"
```

Likewise:

```ars
-notify()
```

must mean unary minus applied to the CallExpression.

Parser performs no semantic type checking.

---

# Existing unary parser integration

Do not break the existing prefix-binding design.

The operand of a unary operator must be able to consume postfix expressions before returning.

For example:

```ars
not target.ready
```

should syntactically become:

```text
UnaryExpression(NOT)
└── MemberExpression
    ├── target
    └── "ready"
```

Do not add special cases only for these examples.

Integrate postfix parsing cleanly into the existing expression pipeline.

---

# Call syntax

Support:

```ars
name()
name(value)
name(a, b)
name(a, b, c)
```

Arguments are normal ARS expressions.

Therefore these should parse:

```ars
f(1 + 2)
f(a = b)
f(1..10)
f(value ?? fallback)
f(not ready)
```

Parser does no argument type validation.

---

# Zero argument call

Source:

```ars
ping()
```

must produce:

```text
CallExpression
├── callee = Identifier("ping")
└── arguments = ()
```

---

# One argument

```ars
print("hello")
```

must produce one StringLiteral argument.

---

# Multiple arguments

```ars
connect(host, 443, 3s)
```

must produce three arguments in exact source order.

---

# Argument order

Argument ordering must be deterministic and preserved exactly.

Do not use sets or dictionaries.

---

# Full expressions as arguments

Comma terminates the current argument expression at the call-grammar level.

Example:

```ars
f(1 + 2, a ?? fallback, 1..10)
```

must produce exactly three arguments:

```text
ADD(1, 2)
NullCoalesceExpression(a, fallback)
RangeExpression(1, 10)
```

The Pratt parser should naturally stop at COMMA because COMMA is not an expression infix operator.

---

# Nested calls

Support:

```ars
outer(inner(10))
```

Expected conceptually:

```text
CallExpression outer
└── arguments
    └── CallExpression inner
        └── 10
```

---

# Calling call results

Because calls are generic postfix expressions, support:

```ars
factory()(value)
```

Conceptually:

```text
CallExpression
├── callee = CallExpression
│   ├── callee = Identifier("factory")
│   └── arguments = ()
└── arguments
    └── Identifier("value")
```

Do not restrict callee to Identifier.

---

# Grouped callee

This should also parse:

```ars
(factory)(value)
```

Grouping returns the inner expression; the following call postfix applies to it.

No GroupingExpression node is introduced.

---

# Member access

Support:

```ars
response.data
target.host
config.timeout
```

MemberExpression may wrap any expression.

Do not require the object to be Identifier.

---

# Chained member access

Support:

```ars
response.data.value
```

Conceptually:

```text
MemberExpression
├── object = MemberExpression
│   ├── response
│   └── "data"
└── "value"
```

Chaining is left-to-right.

---

# Call after member

Support:

```ars
target.ping()
```

Conceptually:

```text
CallExpression
└── callee = MemberExpression
    ├── target
    └── "ping"
```

Do NOT add MethodCallExpression.

---

# Member after call

Support:

```ars
load().status
```

Conceptually:

```text
MemberExpression
├── object = CallExpression(load, ())
└── "status"
```

---

# Complex postfix chain

Critical ARS case:

```ars
target.tcp(443).open()
```

must parse through repeated postfix construction.

Conceptually:

```text
CallExpression
└── callee = MemberExpression
    ├── object = CallExpression
    │   ├── callee = MemberExpression
    │   │   ├── object = Identifier("target")
    │   │   └── member = "tcp"
    │   └── arguments
    │       └── NumberLiteral(443)
    └── member = "open"
```

Do not special-case network method names.

`tcp`, `open`, `ping` are ordinary member names at Parser level.

---

# Longer chain

The parser architecture should naturally support:

```ars
a.b().c.d(1, 2).e()
```

No fixed chain-length limit.

Do not hard-code a maximum number of postfix operations.

---

# Postfix and arithmetic

Source:

```ars
a.value + b.value * 2
```

must parse with MemberExpressions as arithmetic operands.

Postfix binds before arithmetic.

---

# Postfix and comparison

Source:

```ars
response.code = 200
```

can now parse completely:

```text
EQUAL
├── MemberExpression(response, "code")
└── 200
```

Remember `=` is equality, not assignment.

---

# Postfix and logical operators

Example:

```ars
target.ready and target.healthy
```

must build member expressions before AND.

---

# Postfix and null coalescing

A previously incomplete realistic ARS expression can now parse:

```ars
config.timeout ?? 3s
```

Expected:

```text
NullCoalesceExpression
├── MemberExpression(config, "timeout")
└── DurationLiteral("3s")
```

---

# Postfix and ranges

Postfix endpoints now work:

```ars
config.start..config.end
```

Expected RangeExpression with MemberExpression start/end.

Calls may also be range endpoints:

```ars
start()..end()
```

Do not execute either call.

---

# Membership with calls

Example:

```ars
port in target.ports()
```

may parse syntactically.

No runtime type validation.

---

# Calls in arguments

Support:

```ars
send(resolve(host), port)
```

and nested member/call argument expressions.

---

# Empty argument list

After LPAREN, if current token is RPAREN:

```text
arguments = ()
```

consume RPAREN and finish call.

Do not call parse_expression() on RPAREN.

---

# Argument parsing algorithm

Conceptually:

```text
consume LPAREN

if current is RPAREN:
    consume RPAREN
    arguments = ()
else:
    parse expression
    while COMMA:
        consume COMMA
        parse another expression

    require RPAREN
```

Use existing:

```text
match()
expect()
ParserError
```

where appropriate.

---

# Trailing comma

Unless the authoritative ARS 0.0.1 specification explicitly permits trailing commas in call argument lists, do NOT accept:

```ars
f(1,)
```

for this milestone.

After COMMA, another expression is required.

Thus:

```ars
f(1,)
```

should fail at RPAREN.

Do not silently add trailing-comma grammar.

---

# Leading comma

Source:

```ars
f(,1)
```

must fail at COMMA because COMMA cannot begin an expression.

---

# Double comma

Source:

```ars
f(1,,2)
```

must fail at the second COMMA.

---

# Missing comma

Source:

```ars
f(1 2)
```

must fail when call parsing expects:

```text
COMMA
or
RPAREN
```

and encounters the second NUMBER.

Do not silently treat adjacent expressions as arguments.

---

# Missing RPAREN

Source:

```ars
f(1
```

must raise ParserError at EOF while requiring RPAREN.

---

# Missing RPAREN with multiple args

```ars
f(1, 2
```

must likewise fail at EOF.

---

# Empty/incomplete call

Source:

```ars
f(
```

must fail at EOF.

Do not create an incomplete CallExpression.

---

# NEWLINE in argument list

Do NOT introduce a new general implicit-line-continuation policy in this milestone.

Existing NEWLINE tokens remain visible.

Unless the authoritative ARS 0.0.1 specification explicitly requires multiline call arguments now, keep this milestone focused on single-line call argument syntax.

Thus a physical NEWLINE encountered where an argument or closing RPAREN is required may produce ParserError.

Do not globally skip NEWLINE inside Parser.

If current specification clearly defines multiline call formatting, implement only the smallest delimiter-local handling required and report that decision explicitly.

---

# Member access errors

These are invalid:

```ars
response.
```

```ars
response.()
```

After DOT, require IDENT.

Missing member at EOF must raise ParserError.

LPAREN immediately after DOT must raise ParserError.

---

# Member access does not consume invalid member

Use existing `expect(TokenType.IDENT, ...)` semantics.

Do not create an empty member string.

---

# DOT at expression start

Source:

```ars
.member
```

must NOT become MemberExpression.

Member access is postfix and requires a left expression.

DOT remains invalid as an ordinary expression-start token.

This is especially important because future ARS named/system flags use forms such as:

```ars
.timeout: 2s
.critical
```

Those are NOT implemented by this task and must not be confused with member access.

---

# Named/system flags are out of scope

Do NOT implement call syntax such as:

```ars
request(.timeout: 2s)
```

or:

```ars
scan(.critical)
```

during this task.

ARS `.flag` syntax has a separate grammatical role.

Do not reinterpret a leading DOT as an implicit member of some hidden receiver.

---

# Member assignment remains out of scope

Source such as:

```ars
response.code: 200
```

belongs to future statement grammar.

This task only parses:

```ars
response.code
```

as an expression.

---

# Indexing remains unsupported

Do NOT implement:

```ars
values[0]
response["data"]
```

LBRACKET is not a postfix operator in TASK 024.

Example:

```ars
values[0]
```

may parse Identifier("values") and leave LBRACKET current.

Do not add IndexExpression.

---

# List literals remain unsupported

Do not add:

```ars
[1, 2, 3]
```

as a primary expression.

This milestone concerns calls/member access only.

---

# Postfix composition algorithm

A clean structure is conceptually:

```text
_parse_prefix()
    ↓
base expression
    ↓
_parse_postfix(base)
    ↓
possibly chained expression
```

or equivalent integration into the Pratt parser.

The important requirement is that postfix processing happens before lower-precedence infix operators consume the resulting expression.

Do not rewrite the whole parser if a small extension suffices.

---

# Recommended postfix loop

Conceptually:

```python
expression = parse_prefix_base()

while True:
    if current is LPAREN:
        expression = parse_call(expression)
        continue

    if current is DOT:
        expression = parse_member(expression)
        continue

    break
```

Then the normal infix Pratt loop operates on the completed postfix expression.

Exact structure may differ according to existing parser code.

---

# Postfix with unary implementation

Be careful with the existing unary recursion.

Required parse:

```ars
-target.ping()
```

must result in:

```text
UnaryExpression(MINUS)
└── CallExpression
    └── MemberExpression(target, "ping")
```

This is a critical precedence test.

---

# Grouping plus postfix

These should work:

```ars
(target).ping()
(target.ping)()
(factory())()
```

Grouping remains syntax-only.

---

# Literal postfix syntax

Parser should not perform type validation.

Therefore if the token grammar permits it, syntax such as:

```ars
"hello".length
```

may construct a MemberExpression.

Likewise:

```ars
1(2)
```

may syntactically construct a CallExpression.

Whether those operations are valid is future validator/interpreter responsibility.

Do not hard-code type restrictions into Parser.

---

# Function call versus grouping

Distinguish by parser position.

At expression start:

```ars
(10)
```

is grouping.

After an already parsed expression:

```ars
f(10)
```

LPAREN is call postfix syntax.

No lexer distinction is required.

---

# Call argument source positions

Each argument retains the positions from its own AST expression.

CallExpression begins at its callee.

No argument-span/end-span machinery is required.

---

# Member name source position

For this milestone MemberExpression stores only:

```text
object
member string
```

Do not add:

```text
member_line
member_column
```

unless the existing AST diagnostic design already explicitly requires it.

The overall node's start position is sufficient for the current AST foundation.

---

# No method binding semantics

`target.ping()` is syntactically:

```text
CallExpression(
    callee=MemberExpression(target, "ping"),
    arguments=()
)
```

Parser does NOT decide:

- whether `ping` exists;
- whether it is callable;
- what `self` means;
- how target is passed;
- whether the member is a property or method.

Those are runtime semantics.

---

# No safe-navigation operator

Do NOT invent:

```text
?.
```

or similar optional chaining.

Bare `?` remains unsupported by lexer.

---

# No keyword arguments

Do not implement Python-style:

```ars
connect(port = 443)
```

as keyword arguments.

Within ARS expression grammar `=` is equality.

If used inside a call argument:

```ars
f(a = b)
```

it is an equality BinaryExpression argument.

Do not reinterpret it.

---

# No named ARS flags yet

Likewise do not interpret:

```ars
f(.timeout: 3s)
```

as a normal positional expression.

Named/system flags will get their own explicit grammar later.

---

# Tests

Add focused tests, preferably:

```text
tests/ast/test_postfix_expressions.py
tests/parser/test_postfix_expressions.py
```

or equivalent current organization.

Do not remove existing expression tests.

---

# AST tests — MemberExpression

Verify:

- derives from Expression/Node;
- stores object;
- stores exact member spelling;
- line/column equal object start;
- structurally equal nodes compare equal;
- immutability remains intact.

---

# AST tests — CallExpression

Verify:

- derives from Expression/Node;
- stores callee;
- stores arguments tuple;
- zero arguments uses `()`;
- argument order preserved;
- line/column equal callee start;
- equality/immutability remain consistent.

---

# Parser test — simple member

```ars
response.data
```

must return MemberExpression.

---

# Parser test — chained member

```ars
response.data.value
```

must produce nested MemberExpressions.

---

# Parser test — zero-arg call

```ars
ping()
```

must return CallExpression with zero arguments.

---

# Parser test — one argument

```ars
print("hello")
```

---

# Parser test — multiple arguments

```ars
connect(host, 443, 3s)
```

must preserve all three arguments in order.

---

# Parser test — expression arguments

```ars
f(1 + 2, value ?? fallback, 1..10)
```

must produce three complete argument AST expressions.

---

# Parser test — nested calls

```ars
outer(inner(10))
```

---

# Parser test — call result called again

```ars
factory()(value)
```

must produce nested CallExpressions.

---

# Parser test — member call

```ars
target.ping()
```

must use composition:

```text
CallExpression(MemberExpression(...))
```

not MethodCallExpression.

---

# Parser test — member after call

```ars
load().status
```

---

# Parser test — critical chain

```ars
target.tcp(443).open()
```

verify exact nested structure.

---

# Parser test — longer chain

```ars
a.b().c.d(1, 2).e()
```

verify the parser can repeatedly compose postfix operations.

---

# Postfix precedence with unary

```ars
-target.value
```

must have MemberExpression inside UnaryExpression.

Test also:

```ars
-target.ping()
```

---

# Postfix precedence with arithmetic

```ars
a.value + b.value * 2
```

must preserve normal arithmetic precedence after member parsing.

---

# Postfix with comparison

```ars
response.code = 200
```

must have MemberExpression on equality left side.

---

# Postfix with logical

```ars
target.ready and target.healthy
```

---

# Postfix with null coalescing

```ars
config.timeout ?? 3s
```

must now parse fully.

---

# Postfix with range

```ars
config.start..config.end
```

must produce MemberExpressions as range endpoints.

Test:

```ars
start()..end()
```

as well.

---

# Grouped postfix

Test:

```ars
(target).ping()
```

and:

```ars
(factory)(value)
```

---

# Leading DOT rejected

```ars
.member
```

must fail as an expression start.

Do not turn it into MemberExpression.

---

# Missing member

```ars
response.
```

must raise ParserError.

---

# Invalid member token

```ars
response.()
```

must raise ParserError.

---

# Empty call

```ars
f()
```

must succeed.

---

# Leading comma

```ars
f(,1)
```

must fail.

---

# Trailing comma

Unless specification explicitly allows it:

```ars
f(1,)
```

must fail.

---

# Double comma

```ars
f(1,,2)
```

must fail.

---

# Missing comma

```ars
f(1 2)
```

must fail.

---

# Missing RPAREN

```ars
f(1
```

must fail at EOF.

---

# Incomplete empty call

```ars
f(
```

must fail at EOF.

---

# Nested missing RPAREN

```ars
outer(inner(1)
```

must produce ParserError rather than raw IndexError.

---

# Indexing remains unsupported

```ars
values[0]
```

must not produce IndexExpression.

Verify the parser leaves LBRACKET current after the currently supported expression.

---

# Named flag remains unsupported

A leading:

```text
DOT
```

inside an argument position must not magically become member syntax without a left receiver.

Do not implement `.timeout` flags.

---

# Lexer → Parser → AST integration

Use the real Lexer for representative expressions:

```ars
print("hello")
target.ping()
target.tcp(443).open()
response.data
response.code = 200
config.timeout ?? 3s
config.start..config.end
start()..end()
f(1 + 2, value ?? fallback, 1..10)
-target.ping()
```

Verify the complete path:

```text
SOURCE
 ↓
LEXER
 ↓
TOKENS
 ↓
PRATT + POSTFIX PARSER
 ↓
AST
```

---

# Existing regression

Run every existing:

```text
lexer
AST
cursor
primary
grouping
unary
arithmetic
comparison
logical
null-coalescing
range
```

test.

Do not alter their expected semantics merely to simplify postfix implementation.

---

# Full regression

Run:

```text
python -m pytest
```

All tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- IndexExpression;
- `[]` postfix indexing;
- list literals;
- dictionaries;
- named/system `.flags`;
- keyword arguments;
- trailing commas unless explicitly required by the current specification;
- Program parsing;
- statement parsing;
- assignments;
- constant declarations;
- NEWLINE statement handling;
- INDENT/DEDENT blocks;
- functions;
- return;
- if;
- for;
- loop;
- collect;
- except;
- when;
- validator;
- interpreter;
- runtime;
- member resolution;
- call execution.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. MemberExpression exists.
2. CallExpression exists.
3. AST nodes remain lexer/runtime independent.
4. simple member access parses.
5. chained member access parses.
6. zero/multi-argument calls parse.
7. arguments are full expressions.
8. nested calls parse.
9. calls can apply to arbitrary expression results.
10. member access can apply to arbitrary expression results.
11. repeated call/member chaining works.
12. `target.tcp(443).open()` produces compositional AST.
13. postfix binds tighter than unary.
14. postfix binds tighter than every infix operator.
15. grouping composes with postfix.
16. calls/member access compose with ranges and `??`.
17. missing members/call delimiters produce ParserError.
18. named/system flags remain unimplemented.
19. indexing remains unimplemented.
20. statements remain unimplemented.
21. full test suite passes.
22. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact MemberExpression / CallExpression and postfix parsing functionality.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## AST design

Confirm:

```text
target.ping()
```

is represented through composition of:

```text
MemberExpression
CallExpression
```

with no MethodCallExpression.

## Postfix precedence

Confirm current precedence:

```text
postfix call/member
unary
* / %
+ -
..
comparisons/is/in
and
or
??
```

## Chaining

Confirm representative:

```ars
target.tcp(443).open()
```

works without special-casing network names.

## Semantics boundary

Confirm Parser does not resolve members, invoke calls, or validate callable/member types.

## Unsupported syntax

Confirm:

- indexing not implemented;
- named/system flags not implemented;
- statements not implemented.

## Ambiguities

Report any specification ambiguity involving:

- trailing commas;
- multiline call arguments;
- keyword member names;
- call argument grammar.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅

EXPRESSION PARSER
├── primary ✅
├── grouping ✅
├── postfix calls/member ✅
├── unary ✅
├── arithmetic ✅
├── ranges ✅
├── comparisons ✅
├── logic ✅
└── null coalescing ✅

STATEMENTS ❌
PROGRAM ❌
INTERPRETER ❌
```

## Next milestone

`Parser: assignment and expression statements`

Do not implement it.
