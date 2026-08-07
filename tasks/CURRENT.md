# TASK 018 — Parser: grouping and Pratt expression foundation

## Goal

Introduce the public expression-parsing entry point and parenthesized expression grouping.

This milestone establishes the foundation on which the ARS Pratt expression parser will be built.

Implement ONLY:

- `parse_expression(...)` as the expression parser entry point;
- parenthesized grouping using `(` and `)`;
- recursive expression parsing inside parentheses;
- delegation to the already implemented primary-expression parser.

Examples that must work:

```ars
10
server
"hello"
true
(10)
(server)
((10))
("hello")
```

Do NOT implement:

- unary operators;
- binary operators;
- arithmetic precedence;
- comparisons;
- logical operators;
- null coalescing;
- ranges;
- function calls;
- member access;
- indexing;
- statements;
- Program parsing.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- expression/grouping/precedence sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- parser cursor tests
- primary-expression parser tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement ARS 0.0.2 or ARS 0.0.3 features.

---

# Existing parser functionality

The Parser already provides cursor primitives:

```text
current()
peek()
advance()
check()
match()
expect()
is_at_end()
```

and:

```text
ParserError
```

It also already parses basic primaries:

```text
IDENT       → Identifier
NUMBER      → NumberLiteral
STRING      → StringLiteral
TRUE/FALSE  → BooleanLiteral
NULL        → NullLiteral
DURATION    → DurationLiteral
PERCENTAGE  → PercentageLiteral
```

Preserve all existing behavior.

---

# Expression parser entry point

Add an expression parsing method conceptually equivalent to:

```python
parse_expression(min_binding_power: int = 0) -> Expression
```

The exact visibility may follow existing parser conventions, but there should now be one clear expression-parsing entry point.

This method will eventually become the Pratt parser.

For TASK 018 its behavior is deliberately limited.

Conceptually:

```text
parse_expression
        ↓
parse prefix/primary form
        ↓
Expression
```

No infix operator loop is required yet.

---

# Why min_binding_power exists now

The upcoming Pratt parser will need recursive calls such as:

```text
parse_expression(binding_power)
```

to implement precedence and associativity.

Therefore establishing a signature such as:

```python
parse_expression(min_binding_power: int = 0)
```

now is appropriate.

However:

TASK 018 does NOT assign binding powers to any operator.

Do not create speculative precedence tables yet.

The parameter may have no observable effect until the future binary-expression milestone.

Do not fake operator handling merely to make the parameter appear used.

---

# Prefix-stage concept

The expression parser should have a clear conceptual prefix stage.

For TASK 018, the valid prefix forms are only:

```text
primary expression
parenthesized expression
```

Conceptually:

```text
parse_expression
      ↓
_parse_prefix
      ├── LPAREN → grouped expression
      └── otherwise → existing primary parser
```

Exact method names may differ.

Do not implement prefix unary operators yet.

---

# Parenthesized grouping

Source:

```ars
(10)
```

tokens:

```text
LPAREN
NUMBER(10)
RPAREN
EOF
```

must parse into:

```text
NumberLiteral(10)
```

The parentheses themselves do NOT require a dedicated production AST node.

---

# Grouping is syntax-only

Do NOT add:

```text
GroupingExpression
ParenthesizedExpression
ParenExpression
```

to `ars/ast.py` during this task.

For ARS 0.0.1, grouping affects how expressions are parsed, not the semantic AST value.

Therefore:

```ars
10
```

and:

```ars
(10)
```

produce equivalent expression trees.

Likewise:

```ars
(((10)))
```

still produces a NumberLiteral.

If the authoritative ARS 0.0.1 specification explicitly requires parentheses to survive in the AST, report that conflict instead of silently inventing a different design.

---

# Grouping algorithm

Conceptually:

```text
if current token is LPAREN:
    consume LPAREN

    parse inner expression recursively

    require RPAREN

    return inner expression
```

Use existing cursor primitives.

In particular, use the existing `expect()` / ParserError infrastructure for the closing parenthesis.

Do not manually recreate parser diagnostics.

---

# Recursive grouping

Nested grouping must work:

```ars
((10))
```

and:

```ars
(((server)))
```

The implementation should naturally recurse through `parse_expression()`.

Do not hard-code a maximum grouping depth.

Normal Python recursion limits are sufficient at this stage.

Do not build an explicit nesting stack solely for parentheses.

---

# Grouped literals

All existing primary expressions must work inside parentheses.

Examples:

```ars
(10)
(3.14)
("hello")
('hello')
(true)
(false)
(null)
(3s)
(92.5%)
(server)
```

Each returns the corresponding existing AST expression node.

---

# AST source positions

Because grouping is syntax-only, the returned AST node keeps the position of the actual inner expression.

Example:

```ars
(10)
```

positions:

```text
LPAREN       column 1
NUMBER(10)   column 2
RPAREN       column 4
```

The resulting NumberLiteral should retain:

```text
line = 1
column = 2
```

Do NOT rewrite the NumberLiteral position to the opening parenthesis.

The AST represents the expression node itself.

---

# Nested grouping positions

Example:

```ars
((server))
```

Identifier position remains the source position of:

```text
server
```

not either opening parenthesis.

No source-position reconstruction is needed.

---

# Consumption semantics

Given:

```text
LPAREN NUMBER RPAREN NEWLINE EOF
^
```

after:

```python
expression = parser.parse_expression()
```

the parser must leave:

```text
NEWLINE
```

as current.

Exactly the complete grouped expression is consumed.

Do NOT consume statement separators.

---

# Ordinary primaries through parse_expression

The new expression entry point must also handle ungrouped primaries.

Example:

```text
NUMBER(10)
NEWLINE
EOF
```

Calling:

```python
parse_expression()
```

must return NumberLiteral(10) and leave NEWLINE current.

Do not require callers to know when to use `parse_primary()` versus `parse_expression()`.

From this milestone onward, future grammar code should generally enter expression grammar through:

```text
parse_expression()
```

---

# Existing primary parser

Do not duplicate Token → AST logic inside `parse_expression()`.

Reuse the existing primary parsing implementation.

Conceptually:

```text
parse_expression
    ↓
prefix stage
    ↓
grouping OR parse_primary
```

There must remain one implementation of mappings such as:

```text
NUMBER → NumberLiteral
STRING → StringLiteral
```

---

# Empty grouping is invalid

Source:

```ars
()
```

must fail.

Tokens:

```text
LPAREN
RPAREN
EOF
```

After consuming LPAREN, the parser attempts to parse an expression.

RPAREN cannot begin an expression.

Raise ParserError at RPAREN.

Do NOT interpret:

```ars
()
```

as:

- null;
- empty tuple;
- empty object;
- empty call;
- empty grouping.

Those semantics do not exist here.

---

# Missing closing parenthesis

Source:

```ars
(10
```

must:

1. consume LPAREN;
2. parse NumberLiteral(10);
3. encounter EOF while expecting RPAREN;
4. raise ParserError at EOF.

The diagnostic should make the missing closing parenthesis understandable.

Example conceptually:

```text
Expected ')' after expression, found EOF at line 1, column 4
```

Exact wording should follow existing parser style.

---

# Wrong token instead of closing parenthesis

Source conceptually:

```ars
(10 20)
```

tokens:

```text
LPAREN
NUMBER(10)
NUMBER(20)
RPAREN
EOF
```

The inner expression currently parses only NUMBER(10).

Then grouping expects RPAREN and sees NUMBER(20).

Raise ParserError at the second NUMBER.

Do not silently accept adjacent expressions.

Do not consume NUMBER(20) before reporting the error.

---

# Closing parenthesis is consumed

For valid:

```ars
(10)
```

RPAREN must be consumed as part of grouping syntax.

After the parse completes, current token is whatever follows the RPAREN.

---

# Unexpected RPAREN

Calling:

```python
parse_expression()
```

while current token is:

```text
RPAREN
```

must fail with ParserError.

A closing parenthesis is not itself an expression.

Do not silently return from expression parsing.

The caller that opened grouping is responsible for consuming the correct RPAREN.

---

# No implicit EOF requirement

`parse_expression()` parses one expression from the current token position.

It does NOT require EOF afterwards.

Example:

```text
NUMBER(10)
RPAREN
EOF
```

Calling parse_expression at NUMBER is valid and leaves RPAREN current.

This is essential for recursive grouping and future statement parsing.

---

# No binary operators yet

Source:

```ars
1 + 2
```

tokens:

```text
NUMBER(1)
PLUS
NUMBER(2)
EOF
```

Calling parse_expression in TASK 018 must return:

```text
NumberLiteral(1)
```

and leave:

```text
PLUS
```

current.

Do NOT construct BinaryExpression.

This behavior is intentionally temporary.

---

# Binary operator inside grouping

Source:

```ars
(1 + 2)
```

must NOT accidentally gain binary-expression support.

TASK 018 behavior:

1. consume LPAREN;
2. parse NumberLiteral(1);
3. expect RPAREN;
4. see PLUS;
5. raise ParserError.

This test is important.

It proves grouping was added without implementing binary operators early.

---

# No unary operators

Source:

```ars
-10
```

must still fail at MINUS.

Likewise:

```ars
(-10)
```

must fail at MINUS inside grouping.

Do not add unary parsing during this milestone.

---

# No `not` prefix yet

Even though:

```text
NOT
```

exists as a token, do NOT implement:

```ars
not ready
```

yet.

Logical unary parsing belongs with the unary-expression milestone.

---

# No ranges

Source:

```ars
1..10
```

still parses only NumberLiteral(1) through `parse_expression()` and leaves RANGE current.

Inside parentheses:

```ars
(1..10)
```

must fail when grouping expects RPAREN and encounters RANGE.

Do not construct RangeExpression.

---

# No null coalescing

Source:

```ars
value ?? fallback
```

currently returns Identifier("value") and leaves NULL_COALESCE.

Inside:

```ars
(value ?? fallback)
```

must fail on NULL_COALESCE while expecting RPAREN.

---

# No calls

Source:

```ars
print("hello")
```

still parses only:

```text
Identifier("print")
```

and leaves LPAREN.

Do NOT confuse postfix call parentheses with grouping parentheses.

Important distinction:

At the beginning of an expression:

```ars
(10)
```

LPAREN represents grouping.

After an already parsed expression:

```ars
print(...)
```

LPAREN will later represent call syntax.

Postfix parsing is NOT implemented yet.

---

# No member access

Source:

```ars
response.data
```

still parses Identifier("response") and leaves DOT.

---

# No lists

Source beginning:

```ars
[1, 2]
```

must still fail at LBRACKET.

Do not add collection literal grammar.

---

# Error behavior

Reuse:

```text
ParserError
```

for all syntax failures.

Do not add a separate:

```text
GroupingError
ParenthesesError
ExpressionError
```

type.

ParserError already exists to represent parser-stage failures.

---

# Failed prefix parse

For an unsupported expression-start token, do not consume it before raising ParserError.

Example:

```text
MINUS NUMBER EOF
^
```

must remain at MINUS after failure.

---

# Group failure does not require rollback

Once the parser has successfully recognized and consumed an opening LPAREN, the parser is committed to grouping.

If parsing inside the grouping later fails, full cursor rollback to the original LPAREN is NOT required.

Example:

```ars
()
```

may leave the cursor at RPAREN when ParserError is raised.

Likewise:

```ars
(10
```

may leave the cursor at EOF.

Transactional parser rollback is not part of this architecture.

Do not add snapshots/backtracking infrastructure.

---

# Pratt foundation

This milestone establishes the API that future Pratt parsing will extend.

Future conceptual architecture:

```text
parse_expression(min_bp)
    ↓
parse prefix expression
    ↓
left expression
    ↓
while current token is a supported infix/postfix operator
      and operator binding power permits:
        consume operator
        parse right side
        build AST
    ↓
return left
```

TASK 018 implements only the first portion:

```text
parse expression
    ↓
parse prefix/primary/grouping
    ↓
return expression
```

Do not implement the future infix loop yet unless it is literally empty/no-op and adds clear value.

Prefer the simplest code that can be extended in TASK 019/020.

---

# No precedence table yet

Do NOT define speculative mappings such as:

```text
PLUS = 10
STAR = 20
EQ = 5
RANGE = ...
NULL_COALESCE = ...
```

Binding-power decisions belong to the operator milestones where their interactions can be tested explicitly.

---

# No BinaryExpression AST yet

Do NOT add:

```text
BinaryExpression
UnaryExpression
GroupingExpression
```

to production AST in this task.

AST expansion will happen alongside the grammar that actually uses those nodes.

---

# Tests

Add focused tests under:

```text
tests/parser/
```

Prefer:

```text
tests/parser/test_expression_grouping.py
```

Do not replace existing primary/cursor tests.

---

# Required tests

## Ungrouped primary through expression entry point

Test:

```ars
10
```

through `parse_expression()`.

Verify NumberLiteral(10).

---

## Identifier through expression entry point

Test:

```ars
server
```

Verify Identifier.

---

## Grouped integer

Source:

```ars
(10)
```

Verify NumberLiteral(10).

---

## Grouped identifier

Source:

```ars
(server)
```

Verify Identifier("server").

---

## Grouped string

Source:

```ars
("hello")
```

Verify StringLiteral("hello").

---

## Grouped boolean

Test:

```ars
(true)
```

and/or:

```ars
(false)
```

---

## Grouped null

Test:

```ars
(null)
```

---

## Grouped duration

Test:

```ars
(3s)
```

---

## Grouped percentage

Test:

```ars
(92.5%)
```

---

## Nested grouping

Source:

```ars
(((10)))
```

must return NumberLiteral(10).

---

## Deep mixed primary grouping

Test something such as:

```ars
((server))
```

and verify exact identifier name.

---

## Grouping does not introduce AST wrapper

Verify grouped:

```ars
(10)
```

returns NumberLiteral directly.

Do not expect a GroupingExpression node.

---

## Inner source position

Using:

```ars
(10)
```

verify NumberLiteral starts at the NUMBER token position:

```text
line 1
column 2
```

not LPAREN column 1.

---

## Exact grouped consumption

Given:

```text
(10)
NEWLINE
EOF
```

after parse_expression current must be NEWLINE.

---

## Empty grouping

Source:

```ars
()
```

must raise ParserError at RPAREN.

---

## Missing RPAREN at EOF

Source:

```ars
(10
```

must raise ParserError at EOF.

---

## Wrong token before closing parenthesis

Source:

```ars
(10 20)
```

must fail at the second NUMBER.

---

## Unexpected RPAREN

Calling parse_expression with RPAREN current must fail without treating RPAREN as an expression.

---

## Extra RPAREN remains outside expression

Given:

```text
10)
```

parse_expression parses NUMBER(10) and leaves RPAREN.

It does not validate the entire token stream.

---

## Binary expression not implemented

Source:

```ars
1 + 2
```

must parse only NumberLiteral(1) and leave PLUS current.

---

## Binary expression inside grouping rejected

Source:

```ars
(1 + 2)
```

must raise ParserError when grouping encounters PLUS instead of RPAREN.

This ensures binary parsing was NOT introduced.

---

## Unary expression still rejected

Source:

```ars
-10
```

must fail at MINUS.

---

## Unary inside grouping rejected

Source:

```ars
(-10)
```

must fail at MINUS.

---

## Range not implemented

Source:

```ars
1..10
```

must parse only NumberLiteral(1) and leave RANGE.

---

## Range inside grouping rejected

Source:

```ars
(1..10)
```

must fail before completing grouping.

---

## Null coalescing not implemented

Source:

```ars
value ?? fallback
```

must parse only Identifier("value") and leave NULL_COALESCE.

---

## Call not implemented

Source:

```ars
print("hello")
```

must parse only Identifier("print") and leave LPAREN.

---

## Member access not implemented

Source:

```ars
response.data
```

must parse only Identifier("response") and leave DOT.

---

# Lexer → Parser → AST integration

Use the real Lexer for several grouping cases.

At minimum:

```ars
(443)
```

must flow:

```text
SOURCE
 ↓
LPAREN NUMBER RPAREN EOF
 ↓
Parser
 ↓
NumberLiteral(443)
```

Also test nested grouping from real source:

```ars
((true))
```

and one grouped string.

---

# Existing parser regression

All cursor tests and primary-expression tests must remain green.

Do not change their semantics to accommodate grouping.

---

# Existing AST regression

AST foundation tests remain green.

No new production AST node is required in this task.

---

# Existing lexer regression

Full lexer suite remains green.

Parser grouping must rely entirely on existing LPAREN/RPAREN tokens.

---

# Explicitly out of scope

Do NOT implement:

- UnaryExpression;
- BinaryExpression;
- GroupingExpression;
- arithmetic;
- precedence tables;
- associativity;
- comparisons;
- `and`;
- `or`;
- `not`;
- `is`;
- `in`;
- null coalescing;
- ranges;
- calls;
- member access;
- indexing;
- list literals;
- dictionary literals;
- Program parsing;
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
- runtime.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. `parse_expression()` exists as the expression grammar entry point.
2. existing primaries parse through it.
3. `(expression)` grouping works for currently supported primaries.
4. nested grouping works.
5. grouping recursively uses expression parsing.
6. parentheses are consumed correctly.
7. no GroupingExpression production node was added.
8. inner AST source position is preserved.
9. empty grouping fails.
10. missing RPAREN fails with ParserError.
11. incorrect token before RPAREN fails.
12. unary operators remain unsupported.
13. binary operators remain unsupported.
14. ranges/null-coalescing/calls/member access remain unsupported.
15. existing parser cursor and primary tests pass.
16. full project test suite passes.
17. no next-stage operator grammar was implemented.

---

# Completion response

Report:

## Implemented

Exact expression/grouping behavior added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Pratt foundation

Explain briefly how the new expression entry point can be extended by later prefix/infix parsing.

## Grouping semantics

Confirm parentheses are syntax-only and do not create a GroupingExpression AST node.

## Decisions

Only decisions authorized by this task.

## Ambiguities

Any ARS 0.0.1 grouping/expression ambiguity discovered.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PARSER CURSOR ✅
PRIMARY EXPRESSIONS ✅
GROUPING ✅
PRATT ENTRY POINT ✅
UNARY EXPRESSIONS ❌
INFIX EXPRESSIONS ❌
STATEMENTS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: unary expressions`

Do not implement it.
