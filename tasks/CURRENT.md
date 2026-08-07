# TASK 028 — Parser: block statement lists with INDENT / DEDENT

## Goal

Implement reusable indentation-based block parsing for ARS 0.0.1.

This milestone adds the grammar primitive that future compound statements will reuse:

```text
NEWLINE
INDENT
    statement
    statement
    ...
DEDENT
```

Conceptually, future grammar will use it like:

```text
parse IF header
expect COLON
parse_block()
```

or:

```text
parse FUNC header
expect COLON
parse_block()
```

TASK 028 does NOT implement IF, FUNC, FOR, LOOP, EXCEPT, WHEN, or any other block owner.

It implements only:

- `Block` AST;
- block statement-list parsing;
- NEWLINE handling around a block;
- INDENT consumption;
- DEDENT consumption;
- nested statement-list boundary infrastructure;
- statement boundary support for DEDENT.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- block / indentation / statement-list sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- lexer indentation tests
- Program parsing tests
- statement parsing tests

Current target remains:

```text
ARS 0.0.1
```

Do not implement later-version behavior.

---

# Existing parser status

Currently completed:

```text
SOURCE → LEXER → TOKENS

EXPRESSION PARSER ✅

STATEMENTS
├── AssignmentStatement ✅
├── ConstantDeclaration ✅
└── ExpressionStatement ✅

Program / top-level NEWLINE handling ✅
```

The lexer already emits:

```text
NEWLINE
INDENT
DEDENT
EOF
```

according to indentation structure.

TASK 028 makes the Parser understand INDENT/DEDENT as nested statement-list structure.

---

# New AST node — Block

Add:

```text
Block
```

deriving from:

```text
Node
```

Conceptual structure:

```python
Block(
    line: int,
    column: int,
    statements: tuple[Statement, ...],
)
```

A Block is NOT itself a Statement.

Preferred hierarchy:

```text
Node
├── Program
├── Block
├── Statement
│   ├── AssignmentStatement
│   ├── ConstantDeclaration
│   └── ExpressionStatement
└── Expression
```

Do not make Block inherit from Statement.

A block is a structural container owned by a future compound statement.

---

# Block statements are immutable

Use:

```python
tuple[Statement, ...]
```

for the final Block statement collection.

A temporary list while parsing is fine.

Do not expose a mutable production AST list.

Preserve existing AST immutability conventions.

---

# Block source position

Use the consumed:

```text
INDENT
```

token's source position as the Block position.

Conceptually:

```python
Block(
    line=indent_token.line,
    column=indent_token.column,
    statements=...,
)
```

This identifies the source line where the indented suite begins.

Do not use the owning header's position because the Block does not receive the header AST.

If the authoritative ARS 0.0.1 specification explicitly defines a different Block source-position convention, report the conflict.

---

# No Block execution behavior

Do NOT add:

```python
block.execute()
block.evaluate()
```

or scope/runtime fields.

Block is passive AST structure only.

---

# parse_block()

Add a reusable parser primitive conceptually equivalent to:

```python
parse_block() -> Block
```

Its precondition:

```text
the owning compound-statement parser has already consumed COLON
```

and current token is expected to begin the block separator sequence.

Conceptual future use:

```python
self.expect(TokenType.COLON)
body = self.parse_block()
```

TASK 028 tests may call parse_block directly after manually positioning the Parser after a fake header COLON.

---

# Block opening grammar

After the owning header's COLON has already been consumed, a block requires:

```text
NEWLINE
[optional additional blank/comment NEWLINEs]
INDENT
```

Therefore:

```ars
header:
    value: 10
```

conceptually reaches parse_block with:

```text
NEWLINE
INDENT
IDENT
COLON
NUMBER
...
```

parse_block must:

1. require at least one NEWLINE;
2. consume additional NEWLINEs that occur before the first significant body line;
3. require INDENT;
4. parse the body statement list.

---

# Why additional NEWLINEs before INDENT are allowed

Blank/comment-only lines between a header and its first real body statement must not destroy indentation parsing.

Example:

```ars
header:

    value: 10
```

Likewise:

```ars
header:
    -- explanation
    value: 10
```

The lexer does not produce INDENT for a blank/comment-only line.

It emits NEWLINEs until the first significant indented line.

Therefore parse_block must allow:

```text
NEWLINE
NEWLINE
NEWLINE
INDENT
...
```

before the first body statement.

Do not require INDENT immediately after exactly one NEWLINE.

---

# A block must actually be indented

Example:

```ars
header:
value: 10
```

does NOT contain an indented body.

After consuming header COLON and NEWLINE(s), parse_block sees IDENT rather than INDENT.

Raise ParserError.

Do not silently treat `value: 10` as the body.

---

# Comment-only content is not a block

Example:

```ars
header:
    -- comment
next: 10
```

does not contain a real indented statement body.

Comment-only lines do not produce AST statements and do not establish an indentation block.

parse_block must eventually fail because no INDENT begins a significant body.

Do not create an empty Block merely from a comment.

---

# Empty Block

For ARS 0.0.1 this parser milestone requires at least one real Statement inside an indentation block.

Do NOT accept a conceptual token sequence:

```text
NEWLINE
INDENT
DEDENT
```

as a valid source block.

Raise ParserError when DEDENT appears before the first body Statement.

Do not introduce:

```text
pass
EmptyStatement
```

or implicit empty-block semantics.

If the authoritative specification explicitly allows empty blocks, report that conflict.

---

# Block body grammar

After INDENT:

```text
statement
NEWLINE*
statement
NEWLINE*
...
DEDENT
```

The body contains normal existing Statement AST nodes.

For TASK 028 those may be:

```text
AssignmentStatement
ConstantDeclaration
ExpressionStatement
```

Future milestones will add compound statements using the same parser.

---

# Reuse parse_statement()

Do NOT duplicate statement dispatch inside block parsing.

Use:

```python
parse_statement()
```

for each body statement.

This means the existing:

```text
assignment
constant declaration
expression statement
```

grammar behaves identically at top level and inside blocks.

---

# Blank lines inside Block

Allow blank lines between body statements.

Example:

```ars
header:
    a: 1


    b: 2
```

must produce:

```text
Block
├── AssignmentStatement("a")
└── AssignmentStatement("b")
```

No EmptyStatement nodes.

---

# Comment-only lines inside Block

Comments are already removed by Lexer.

Their physical NEWLINEs may remain.

Example:

```ars
header:
    a: 1

    -- explanation
    -- another comment

    b: 2
```

must still produce exactly two Statements.

Parser does not reimplement comments.

---

# Trailing blank/comment lines in a Block

Example:

```ars
header:
    a: 1

    -- final body comment

next: 2
```

The lexer may defer DEDENT until it reaches the next significant lower-indented line.

parse_block may therefore encounter multiple NEWLINEs before DEDENT.

Consume those permitted NEWLINEs and then consume the closing DEDENT.

Do not create statements for them.

---

# DEDENT closes exactly one Block

parse_block owns and consumes the DEDENT corresponding to its INDENT.

Conceptually:

```text
INDENT
    body
DEDENT
```

Both structural tokens belong to parse_block.

After successful parse_block:

```text
current token = first token after that block
```

or EOF.

---

# Consecutive DEDENTs

Future nested blocks may produce:

```text
DEDENT
DEDENT
```

Each parse_block consumes exactly its own closing DEDENT.

Do NOT consume every consecutive DEDENT indiscriminately.

One block parser owns one matching structural level.

---

# Statement boundary change

TASK 025 introduced statement boundary validation using:

```text
NEWLINE
EOF
```

Nested block parsing requires one additional valid boundary:

```text
DEDENT
```

Update the statement-boundary concept to:

```text
NEWLINE
DEDENT
EOF
```

This is necessary because the lexer may flush DEDENT before EOF when the final body statement has no physical trailing newline.

---

# Critical EOF example

Source conceptually:

```ars
header:
    value: 10
```

with no physical newline after `10` may lex as:

```text
IDENT("header")
COLON
NEWLINE
INDENT
IDENT("value")
COLON
NUMBER(10)
DEDENT
EOF
```

There may be NO NEWLINE between NUMBER and DEDENT.

Therefore:

```text
parse_statement()
```

inside the block must accept DEDENT as a valid statement boundary.

It must leave DEDENT unconsumed.

Then:

```text
parse_block()
```

consumes that DEDENT.

---

# DEDENT is a boundary, not a Statement

Although DEDENT becomes a valid token AFTER a parsed Statement:

```text
parse_statement()
```

called while current token itself is DEDENT must still raise ParserError.

Do not treat DEDENT as:

```text
EmptyStatement
BlockEndStatement
```

It is structural syntax owned by parse_block.

---

# Top-level DEDENT remains invalid

The fact that parse_statement recognizes DEDENT as a possible boundary does NOT mean parse_program should skip DEDENT.

At top level:

```text
DEDENT
```

remains unexpected.

Existing Program behavior must continue to reject it.

---

# Top-level INDENT remains invalid

Likewise parse_program still does NOT skip:

```text
INDENT
```

Unexpected top-level indentation remains ParserError.

Only parse_block consumes INDENT.

---

# Opening NEWLINE ownership

parse_block owns the NEWLINE sequence between a compound-statement header and its INDENT.

Future architecture:

```text
parse IF header
expect COLON
parse_block()
```

Therefore the future IF parser should NOT itself consume the header's terminating NEWLINE before invoking parse_block.

This division should be explicit.

---

# Internal NEWLINE ownership

Within an opened block:

```text
parse_statement()
    parses one statement and leaves NEWLINE/DEDENT

parse_block()
    consumes permitted NEWLINE separators between body statements
```

This mirrors top-level ownership:

```text
parse_program()
    consumes top-level NEWLINE separators
```

---

# Responsibility model

After TASK 028:

```text
parse_expression()
    owns expression grammar

parse_statement()
    owns one statement
    does not consume separators
    accepts NEWLINE / DEDENT / EOF as valid boundary

parse_program()
    owns top-level NEWLINE separators

parse_block()
    owns:
        header→body NEWLINE sequence
        INDENT
        body NEWLINE separators
        closing DEDENT
```

Keep this architecture clear.

---

# No global NEWLINE skipping

Do NOT modify cursor primitives or parse_expression to automatically skip NEWLINE.

NEWLINE remains contextual syntax.

Only:

```text
parse_program
parse_block
```

consume NEWLINE in explicitly permitted locations.

---

# No global INDENT/DEDENT skipping

Likewise do not hide structural tokens in:

```text
current()
peek()
advance()
check()
match()
expect()
parse_expression()
```

Block grammar must see them explicitly.

---

# Block after fake header — testing strategy

Since IF/FUNC are intentionally not implemented yet, tests may use a neutral tokenized header solely to position the Parser.

Example real source:

```ars
header:
    a: 1
    b: 2
```

Lexer produces the required structure.

Test may:

1. construct Parser from Lexer output;
2. consume/expect IDENT("header");
3. consume/expect COLON;
4. invoke parse_block();
5. verify returned Block.

This does NOT mean `header:` is a valid ARS statement.

It is only a focused grammar test for the reusable block primitive.

Do not implement a HeaderStatement.

---

# Block with one assignment

Example body:

```ars
header:
    value: 10
```

Block must contain one AssignmentStatement.

---

# Block with multiple statements

```ars
header:
    value: 10
    result: value * 2
    print(result)
```

Block contains three Statements in exact source order.

---

# Block with constant declaration

```ars
header:
    #limit: 10
    value: limit
```

Parser may syntactically create:

```text
Block
├── ConstantDeclaration
└── AssignmentStatement
```

Do not decide constant scope semantics.

---

# Full expressions inside body

Existing expression grammar remains available.

Example:

```ars
header:
    result: target.tcp(443).open()
    ports: 1..100 by 2
    healthy: response.code = 200
```

All should parse as existing Statement nodes inside Block.

No execution occurs.

---

# Block source order

Preserve exact body statement order.

Do not group declarations separately from assignments or expression statements.

---

# Block followed by top-level token

Example testing source:

```ars
header:
    a: 1
    b: 2
next: 3
```

After:

```python
block = parser.parse_block()
```

current token must be:

```text
IDENT("next")
```

The closing DEDENT has already been consumed.

Do NOT consume `next`.

---

# Block ending at EOF

Example:

```ars
header:
    a: 1
```

After successful parse_block:

```text
current == EOF
```

This must work with and without a physical final newline.

---

# Leading blank lines before body

Example:

```ars
header:


    a: 1
```

must still parse one-statement Block.

---

# Comment before first body statement

Example:

```ars
header:
    -- comment

    a: 1
```

must parse one-statement Block if the lexer emits INDENT only at the first significant indented line according to the established lexer contract.

---

# Blank lines inside body

Example:

```ars
header:
    a: 1


    b: 2
```

must preserve only two statements.

---

# Dedenting closes body

Example:

```ars
header:
    a: 1
next: 2
```

`next: 2` is NOT part of the Block.

parse_block returns after consuming DEDENT with current at `next`.

---

# Lower indentation comment does not itself close body

Lexer indentation semantics already ignore comment-only indentation.

Do not independently infer indentation width in Parser.

Parser trusts INDENT/DEDENT tokens.

---

# Parser must not inspect spaces

Do NOT examine source text or count whitespace in Parser.

All indentation information is already represented by:

```text
INDENT
DEDENT
```

Parser operates only on tokens.

---

# Missing initial NEWLINE

A direct token sequence equivalent to:

```text
INDENT
...
```

when parse_block expects the post-header newline must fail.

parse_block's contract includes the required line break after a compound header.

ARS blocks are not same-line blocks.

---

# Same-line block unsupported

Future syntax like:

```ars
if ready: print("yes")
```

is not implemented by this block grammar.

A block begins on a new physical line.

Do not add one-line block syntax.

---

# Missing INDENT

Example:

```ars
header:
value: 10
```

must raise ParserError after the required NEWLINE sequence when parse_block expects INDENT.

---

# Empty/comment-only body

Example:

```ars
header:
    -- only comment
next: 1
```

must fail as an absent indented statement block.

Do not create empty Block.

---

# Immediate DEDENT after INDENT

A manually constructed malformed sequence:

```text
NEWLINE
INDENT
DEDENT
EOF
```

must raise ParserError because at least one Statement is required.

---

# Unexpected nested INDENT

Because no compound statement currently owns a nested Block, a body such as conceptually:

```ars
header:
    a: 1
        b: 2
```

must fail when Parser encounters unexpected INDENT.

Do not flatten nested indentation.

Future IF/FUNC/etc. will consume nested blocks explicitly.

---

# Unexpected EOF before DEDENT

Real Lexer normally flushes open indentation levels before EOF.

Nevertheless Parser should fail clearly if handed a malformed token stream such as:

```text
NEWLINE
INDENT
IDENT COLON NUMBER
NEWLINE
EOF
```

without DEDENT.

Do not silently close the block at EOF.

The token-stream contract for a real Lexer includes explicit DEDENT.

---

# One Block consumes one DEDENT

For a manually constructed stream:

```text
NEWLINE
INDENT
...
DEDENT
DEDENT
EOF
```

the current parse_block should consume only the first DEDENT.

The second remains current for the outer structural owner.

---

# Program regression

Existing Program parsing of ordinary top-level code must remain unchanged:

```ars
#limit: 10

value: 5
print(value)
```

must still parse normally.

---

# Top-level indentation regression

This remains invalid:

```ars
    value: 10
```

parse_program must not reinterpret it as a free-standing Block.

A Block requires an owning compound grammar construct.

---

# No anonymous blocks in Program

Do NOT permit:

```text
INDENT
statements
DEDENT
```

as a Program statement.

Block is structural data returned only when explicitly requested by a compound grammar parser.

---

# No IF yet

This source remains unsupported by parse_program:

```ars
if ready:
    print("yes")
```

TASK 028 does not add an IF branch to parse_statement.

The block primitive merely prepares for TASK 029.

---

# No FUNC/FOR/LOOP/etc.

Likewise remain unsupported:

```ars
func test():
    ...

for value in values:
    ...

loop 10:
    ...
```

Do not implement their owners.

---

# No scope creation

A Block does NOT automatically create runtime scope during parsing.

Do not attach:

```text
scope
symbol_table
parent
environment
```

to Block.

Interpreter design will decide scope behavior later.

---

# No validator behavior

Parser does not decide:

- whether ConstantDeclaration is legal in a Block;
- whether an expression statement is useful;
- whether assignments shadow outer bindings;
- whether a block is reachable.

Those are later semantic concerns.

---

# Recommended helper structure

A focused implementation may use something conceptually like:

```python
def parse_block(self) -> Block:
    self.expect(TokenType.NEWLINE, ...)
    self._skip_newlines()

    indent = self.expect(TokenType.INDENT, ...)

    statements = []

    if self.check(TokenType.DEDENT):
        raise ParserError(...)

    while not self.check(TokenType.DEDENT):
        if self.is_at_end():
            raise ParserError(...)

        statement = self.parse_statement()
        statements.append(statement)

        while self.match(TokenType.NEWLINE):
            pass

    self.expect(TokenType.DEDENT, ...)

    return Block(
        line=indent.line,
        column=indent.column,
        statements=tuple(statements),
    )
```

This is conceptual guidance only.

Be careful that consuming pre-INDENT NEWLINEs and body NEWLINEs remain context-specific.

Do not blindly copy this if existing parser helper behavior requires a cleaner implementation.

---

# Reuse or extend `_skip_newlines()`

TASK 027 may already contain a helper used by parse_program.

It may be reused from parse_block if its semantics are exactly:

```text
consume zero or more NEWLINE tokens
```

Do not change it to also consume INDENT/DEDENT.

Do not make it implicit in unrelated parser methods.

---

# Statement-boundary helper

If TASK 025/026 introduced a helper for:

```text
NEWLINE or EOF
```

extend it carefully to recognize:

```text
NEWLINE or DEDENT or EOF
```

as legal tokens following one parsed Statement.

Do not duplicate boundary rules across several statement branches if a focused helper already exists.

---

# Tests

Add focused tests, preferably:

```text
tests/ast/test_block.py
tests/parser/test_block_parsing.py
```

or equivalent existing organization.

Do not remove existing Program/statement tests.

---

# AST test — Block hierarchy

Verify Block is:

```text
Node
```

but NOT:

```text
Statement
Expression
```

---

# AST test — Block fields

Construct:

```python
Block(
    line=2,
    column=1,
    statements=(...),
)
```

and verify:

```text
line
column
statements
```

---

# AST test — tuple

Verify Block statements are immutable ordered tuple according to project conventions.

---

# AST test — equality

Equivalent Block nodes compare equal.

---

# AST test — immutability

Preserve frozen AST behavior.

---

# Parser test — one-statement block

Use fake header positioning:

```ars
header:
    value: 10
```

After consuming header IDENT and COLON, parse_block returns Block with one AssignmentStatement.

---

# Parser test — multiple statements

```ars
header:
    value: 10
    result: value * 2
    print(result)
```

Verify exact statement type/order.

---

# Parser test — constant in block

```ars
header:
    #limit: 10
    value: limit
```

Verify both Statements.

No constant-scope validation.

---

# Parser test — blank lines between body statements

```ars
header:
    a: 1


    b: 2
```

must contain two Statements only.

---

# Parser test — comment lines inside body

Use real Lexer and verify comments create no AST statements.

---

# Parser test — blank lines before first body statement

```ars
header:


    value: 10
```

must parse.

---

# Parser test — comment before first body statement

```ars
header:
    -- comment

    value: 10
```

must parse according to existing lexer indentation contract.

---

# Parser test — block followed by next top-level token

```ars
header:
    a: 1
next: 2
```

After parse_block:

```text
current == IDENT("next")
```

---

# Parser test — final statement before DEDENT

Critical direct/real-Lexer test for source ending with no final physical newline:

```ars
header:
    value: 10
```

Verify parse_statement accepts DEDENT as boundary and parse_block consumes it.

---

# Parser test — source with final newline

Equivalent block with final newline must also parse.

---

# Parser test — trailing blank lines before EOF

```ars
header:
    value: 10


```

must parse and end at EOF after DEDENT.

---

# Parser test — missing indentation

```ars
header:
value: 10
```

must raise ParserError.

---

# Parser test — comment-only body

```ars
header:
    -- nothing
next: 1
```

must not become an empty valid Block.

---

# Parser test — malformed immediate DEDENT

Manual token sequence:

```text
NEWLINE
INDENT
DEDENT
EOF
```

must fail because Block requires at least one Statement.

---

# Parser test — missing DEDENT

Use a direct malformed token sequence ending EOF while block remains logically open.

Must raise ParserError.

---

# Parser test — consume exactly one DEDENT

Manual nested structural tail:

```text
...
DEDENT
DEDENT
EOF
```

parse_block consumes only the first closing DEDENT.

---

# Parser test — nested unexpected INDENT

A body containing an unexplained nested INDENT must fail.

Do not flatten it.

---

# Parser test — DEDENT boundary for parse_statement

Direct token stream:

```text
IDENT
COLON
NUMBER
DEDENT
EOF
```

parse_statement should successfully return AssignmentStatement and leave DEDENT current.

---

# Parser test — DEDENT is not a statement

Calling parse_statement while current is DEDENT must still raise ParserError.

---

# Program regression — top-level DEDENT

parse_program must continue rejecting unexpected DEDENT.

---

# Program regression — top-level INDENT

parse_program must continue rejecting unexpected INDENT.

---

# Program regression — normal source

Existing top-level Program tests must remain green.

---

# IF remains unsupported

Use real source:

```ars
if ready:
    print("yes")
```

and verify parse_program still fails because IF statement parsing is not part of TASK 028.

Do not implement it early.

---

# Full expression body regression

Use:

```ars
header:
    status: target.tcp(443).open()
    ports: 1..100 by 2
    healthy: response.code = 200
    selected: config.timeout ?? 3s
```

Verify existing expression grammar composes correctly inside Block statements.

---

# Full regression

Run:

```text
python -m pytest
```

All lexer, AST, expression, statement, and Program tests must remain green.

---

# Explicitly out of scope

Do NOT implement:

- IfStatement;
- Elif branch AST;
- Else branch AST;
- FunctionDeclaration;
- ReturnStatement;
- ForStatement;
- LoopStatement;
- BreakStatement;
- ContinueStatement;
- Collect;
- Except;
- When guards;
- anonymous top-level blocks;
- same-line blocks;
- parser recovery;
- scopes;
- validator;
- interpreter;
- runtime.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. Block exists as an immutable Node.
2. Block stores ordered tuple[Statement, ...].
3. parse_block() exists.
4. block requires post-header NEWLINE.
5. blank/comment NEWLINEs before INDENT are supported.
6. INDENT is required.
7. at least one real Statement is required.
8. parse_statement() is reused inside the Block.
9. blank/comment-only lines inside Block create no statements.
10. DEDENT closes and is consumed by exactly one Block.
11. parse_statement accepts DEDENT as a valid post-statement boundary.
12. parse_statement called AT DEDENT still fails.
13. EOF without explicit DEDENT is not silently accepted.
14. final statement without physical trailing newline works with Lexer-generated DEDENT.
15. top-level Program still rejects INDENT/DEDENT.
16. IF/FUNC/FOR/LOOP remain unimplemented.
17. no runtime/scope behavior exists.
18. full project suite passes.
19. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact Block AST and parsing behavior.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Structural ownership

Confirm:

```text
parse_statement
    leaves NEWLINE / DEDENT

parse_program
    owns top-level NEWLINE

parse_block
    owns block-opening NEWLINEs
    owns INDENT
    owns internal NEWLINE separators
    owns one closing DEDENT
```

## Block AST

Confirm Block is structural Node with immutable statement tuple and is not a Statement itself.

## DEDENT boundary

Confirm parse_statement now accepts DEDENT after statement content but does not consume it.

## Semantics boundary

Confirm Parser does NOT create scopes or execute Blocks.

## Unsupported grammar

Confirm IF/FUNC/FOR/LOOP remain unsupported.

## Ambiguities

Report any ARS 0.0.1 ambiguity/conflict involving:

- empty blocks;
- blank lines before first body statement;
- Block source position;
- same-line blocks;
- EOF block closure.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
EXPRESSION PARSER ✅
STATEMENTS ✅
PROGRAM ✅
BLOCK STRUCTURE / INDENT / DEDENT ✅

IF / ELIF / ELSE ❌
FUNCTIONS ❌
LOOPS ❌
INTERPRETER ❌
```

## Next milestone

`Parser: if / elif / else statements`

Do not implement it.
