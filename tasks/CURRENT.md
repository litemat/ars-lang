# TASK 027 — Parser: Program and NEWLINE handling

## Goal

Implement whole-program parsing for the currently supported top-level ARS statement subset.

Add:

```python
parse_program() -> Program
```

The parser must now be able to consume a complete ARS source token stream containing:

- assignment statements;
- constant declarations;
- expression statements;
- blank lines;
- comment-only lines as represented by lexer NEWLINE tokens;
- optional final newline;
- EOF.

Example:

```ars
#limit: 10

value: 5
result: value * 2

print(result)
```

must produce conceptually:

```text
Program
├── ConstantDeclaration("limit", 10)
├── AssignmentStatement("value", 5)
├── AssignmentStatement("result", value * 2)
└── ExpressionStatement(print(result))
```

This milestone does NOT implement blocks or new statement kinds.

Do NOT implement:

- INDENT/DEDENT block parsing;
- `if`;
- functions;
- return;
- loops;
- validator;
- interpreter.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- program/statement/newline sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant current parts of `docs/grammar/GRAMMAR.md`
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- current statement/parser tests
- current lexer NEWLINE/indentation tests

Current target remains:

```text
ARS 0.0.1
```

Do not implement later-version features.

---

# Existing statement support

Parser currently supports individual:

```text
AssignmentStatement
ConstantDeclaration
ExpressionStatement
```

through:

```python
parse_statement()
```

`parse_statement()` currently:

- parses exactly one statement;
- validates that the following token is NEWLINE or EOF;
- does NOT consume NEWLINE.

Preserve this behavior.

---

# Program AST

The existing:

```text
Program
```

AST node is now used by the Parser for the first time.

Its:

```text
statements
```

must be an immutable ordered collection, preferably the existing:

```python
tuple[Statement, ...]
```

design.

Do not mutate a Program after construction.

---

# Program source position

Program represents the entire source unit.

Use:

```text
line = 1
column = 1
```

for Program.

This remains true even if the source starts with blank lines or comments.

Example:

```ars


value: 10
```

still produces:

```text
Program(line=1, column=1, ...)
```

Do not set Program position to the first statement.

If the authoritative ARS 0.0.1 specification explicitly defines a different Program source position, report the conflict.

---

# parse_program()

Add:

```python
parse_program() -> Program
```

as the whole-source grammar entry point.

Conceptually:

```text
skip leading NEWLINEs

while current != EOF:
    parse one statement
    append it

    consume statement-separating NEWLINEs

return Program(...)
```

Keep implementation small and explicit.

---

# Ownership of NEWLINE

This milestone establishes a clear responsibility split:

```text
parse_statement()
    parses statement content
    validates boundary
    does NOT consume NEWLINE

parse_program()
    owns top-level NEWLINE consumption
```

Do not change `parse_statement()` to skip or consume NEWLINE automatically.

This separation is required for future block parsing.

---

# Leading blank lines

Source:

```ars


value: 10
```

must parse successfully.

Leading NEWLINE tokens are ignored by Program parsing.

Result:

```text
Program
└── AssignmentStatement("value", 10)
```

No EmptyStatement nodes.

---

# Blank lines between statements

Source:

```ars
a: 1


b: 2
```

must produce exactly two statements.

The blank physical lines do not create AST nodes.

---

# Trailing blank lines

Source:

```ars
a: 1


```

must still produce exactly one AssignmentStatement.

Trailing NEWLINE tokens are consumed before EOF.

---

# Empty source

Source:

```text
""
```

must produce:

```python
Program(
    line=1,
    column=1,
    statements=(),
)
```

No ParserError.

---

# Source containing only NEWLINEs

Example:

```text
"\n\n\n"
```

must produce an empty Program.

---

# Comment-only source

Comments are removed by Lexer but their physical line endings may remain as NEWLINE tokens.

Example:

```ars
-- comment
-- another comment
```

must produce:

```text
Program(statements=())
```

according to existing lexer comment/NEWLINE behavior.

Parser must not reimplement comment scanning.

---

# Comments between statements

Example:

```ars
a: 1

-- explanation
-- another comment

b: 2
```

must produce only:

```text
AssignmentStatement("a", ...)
AssignmentStatement("b", ...)
```

No comment AST nodes.

---

# Statement order

Preserve exact source order.

Example:

```ars
#limit: 10
value: 1
print(value)
result: value + 1
```

Program statements must remain:

```text
1. ConstantDeclaration
2. AssignmentStatement
3. ExpressionStatement
4. AssignmentStatement
```

Do not sort/group by statement type.

---

# Program statement tuple

Construct the final AST using an immutable ordered tuple.

Conceptually:

```python
Program(
    line=1,
    column=1,
    statements=tuple(statements),
)
```

A temporary local list during parsing is fine.

Do not expose a mutable list as the final AST collection.

---

# Single statement program

Source:

```ars
value: 10
```

must parse to Program containing exactly one statement.

Works both:

- with final newline;
- without final newline.

---

# Final newline optional

These must produce equivalent Program ASTs:

```text
"value: 10"
```

and:

```text
"value: 10\n"
```

except source-position details already encoded in tokens where relevant.

Program statement structure must be equivalent.

---

# Multiple statements

Example:

```ars
#limit: 10
value: 5
result: value * 2
print(result)
```

must parse as four statements.

---

# NEWLINE consumption after statement

Given tokens conceptually:

```text
IDENT COLON NUMBER NEWLINE IDENT COLON NUMBER EOF
```

after parse_program completes:

```text
current == EOF
```

All top-level separating NEWLINEs have been consumed.

---

# EOF behavior

`parse_program()` should finish with current token at EOF.

It may use existing EOF-safe cursor semantics.

Do not advance indefinitely past EOF.

Do not fabricate another EOF token.

---

# Do not require a final NEWLINE

This is valid:

```ars
a: 1
b: 2
```

where the second physical line terminates directly at EOF.

---

# Expression statements

Whole-program parsing must support existing ExpressionStatement syntax.

Example:

```ars
print("hello")
target.ping()
1 + 2
```

produces three ExpressionStatements.

Parser still performs no effect checking.

---

# Equality statement regression

Source:

```ars
value = 10
```

inside Program must remain:

```text
ExpressionStatement
└── BinaryExpression(EQUAL)
```

Do not reinterpret it as assignment.

---

# Assignment regression

Source:

```ars
value: 10
```

inside Program remains AssignmentStatement.

---

# Constant regression

Source:

```ars
#limit: 10
```

inside Program remains ConstantDeclaration.

---

# Mixed realistic program

Use an integration case such as:

```ars
#timeout: 3s
#limit: 10

host: "api.example.com"
ports: 1..10

healthy: response.code = 200
selected: config.timeout ?? timeout

print(host)
target.ping()
```

This should parse completely into Program using only already supported statement/expression syntax.

No execution occurs.

---

# Blank lines do not affect statement positions

Each Statement retains its own starting line/column from source tokens.

Program skipping NEWLINEs must not alter token source positions.

---

# CRLF

Whole-program parsing must work identically with:

```text
\r\n
```

line endings because Lexer normalizes them into existing NEWLINE tokens.

Take at least one multi-statement program and compare LF/CRLF AST structure.

Do not add CRLF handling directly inside Parser.

---

# NEWLINE inside grouping/calls

Do not create a new global policy that automatically discards every NEWLINE anywhere in expression parsing.

`parse_program()` consumes NEWLINE only when it is at top-level between statements.

This distinction is critical.

If a NEWLINE occurs inside a context that current expression grammar rejects, it should remain rejected unless that specific grammar already explicitly supports it.

Do not globally make multiline calls/expressions valid.

---

# Top-level INDENT remains unsupported

Example:

```ars
    value: 10
```

Lexer may emit:

```text
INDENT
...
DEDENT
EOF
```

At Program level, INDENT is NOT a blank separator.

Do not skip it.

`parse_program()` must eventually raise ParserError when it encounters an unexpected top-level INDENT.

Top-level indentation grammar is not implemented.

---

# DEDENT remains unsupported at top level

An unexpected:

```text
DEDENT
```

at Program level must not be silently skipped as whitespace.

Blocks will own DEDENT in TASK 028.

---

# Block-shaped source remains unsupported

Example:

```ars
if ready:
    print("yes")
```

must NOT be implemented in this task.

`IF` is still an unsupported statement start and should cause ParserError.

Do not add special handling merely to make Program parsing proceed.

---

# INDENT after currently valid statement

Source conceptually:

```ars
value: 10
    other: 20
```

must not silently flatten both statements into Program.

Unexpected INDENT should fail.

---

# No nested statement lists yet

Program is only the TOP-LEVEL statement list.

Do NOT introduce:

```text
Block
Suite
StatementList
```

AST nodes yet unless already explicitly required.

TASK 028 will define block representation and INDENT/DEDENT ownership.

---

# No automatic recovery

If one statement is malformed, parse_program should fail with ParserError.

Do NOT:

- skip to next NEWLINE;
- collect multiple errors;
- return a partially successful Program.

Example:

```ars
a: 1
b:
c: 3
```

must fail at the malformed second statement.

No error recovery yet.

---

# Statement boundary remains authoritative

`parse_statement()` already rejects trailing unsupported syntax.

Therefore whole Program parsing must also reject cases such as:

```ars
values[0]
next: 10
```

because unsupported indexing must fail before Program moves to the next statement.

Do not swallow syntax until NEWLINE.

---

# Two statements on same line invalid

Source conceptually:

```ars
a: 1 b: 2
```

must fail statement-boundary validation.

Do not treat whitespace as a statement separator.

ARS statement separation is NEWLINE/structural syntax.

---

# Colon chaining remains invalid

Example:

```ars
a: b: c
```

still fails.

Program parsing does not change statement grammar.

---

# Semicolon remains unsupported

Do not add:

```ars
a: 1; b: 2
```

No SEMICOLON token/grammar exists.

---

# Empty lines are not statements

Do NOT create:

```text
EmptyStatement
BlankStatement
NewlineStatement
CommentStatement
```

AST nodes.

Blank/comment-only lines disappear at Program grammar level.

---

# Program parsing should use parse_statement()

Do not duplicate statement dispatch inside `parse_program()`.

Conceptually:

```python
statement = self.parse_statement()
```

must remain the single statement parser.

This ensures future statement types need to be added to one dispatcher.

---

# Recommended helper

A small parser helper such as:

```python
_skip_newlines()
```

is appropriate if it keeps `parse_program()` clear.

Its scope must be explicit.

Do NOT call it implicitly from:

```text
current
peek
advance
parse_expression
parse_statement
```

It should be invoked only from grammar locations that explicitly permit blank/separating lines.

---

# No broad whitespace abstraction

Do not combine:

```text
NEWLINE
INDENT
DEDENT
```

into a generic "whitespace" class.

They have different grammatical meaning.

Program skips NEWLINE only.

---

# parse_program with parser initially at EOF

This is the valid empty-program case.

Return empty Program rather than ParserError.

This differs intentionally from:

```python
parse_statement()
```

at EOF, which remains invalid.

---

# Calling parse_statement manually remains unchanged

Do not adjust TASK 025 behavior.

Example:

```ars
a: 1
b: 2
```

If the caller manually invokes `parse_statement()` only once, current should still be NEWLINE after the first statement.

Only `parse_program()` consumes it.

---

# Tests

Add focused tests, preferably:

```text
tests/parser/test_program_parsing.py
```

Existing Program AST tests may be extended if necessary.

Do not remove statement-level tests.

---

# Required tests — empty program

Input:

```text
""
```

Expected:

```text
Program(statements=())
```

---

# Only blank lines

Input:

```text
"\n\n\n"
```

Expected empty Program.

---

# Only comments

Use real Lexer with comment-only source and verify empty Program according to existing NEWLINE behavior.

---

# Leading blank lines

```ars


value: 10
```

must produce one AssignmentStatement.

---

# Trailing blank lines

```ars
value: 10


```

must produce one statement.

---

# Blank lines between statements

```ars
a: 1


b: 2
```

must produce two ordered AssignmentStatements.

---

# Single assignment program

```ars
value: 10
```

---

# Single constant program

```ars
#limit: 10
```

---

# Single expression statement program

```ars
print("hello")
```

---

# Mixed program

```ars
#limit: 10

value: 5
result: value * 2

print(result)
```

Verify exact statement count/order/types.

---

# Equality versus assignment in Program

Input:

```ars
value: 10
check: value = 10
value = 10
```

Expected:

```text
AssignmentStatement
AssignmentStatement(value=BinaryExpression(EQUAL))
ExpressionStatement(BinaryExpression(EQUAL))
```

---

# Constant versus assignment in Program

```ars
#limit: 10
limit: 5
```

Parser should build two syntactically valid statements.

No semantic constant-reassignment check yet.

---

# Statement positions

Use a program with leading blank lines and verify the actual statement line numbers remain correct.

---

# Program position

Regardless of leading blanks:

```text
Program.line == 1
Program.column == 1
```

---

# Final newline equivalence

Compare:

```text
"value: 10"
```

and:

```text
"value: 10\n"
```

AST structures should be equivalent.

---

# Many trailing NEWLINEs

Verify Parser finishes at EOF.

---

# Comments between statements

Example:

```ars
a: 1
-- comment

-- another
b: 2
```

must produce two statements only.

---

# CRLF multi-statement program

Verify same AST type/value structure as LF input.

---

# Parser ends at EOF

After successful parse_program:

```text
parser.current().type == EOF
```

---

# parse_statement behavior regression

Prove it still leaves NEWLINE untouched when called directly.

Do not let parse_program implementation accidentally change it.

---

# Unexpected top-level INDENT

Use a token stream or real source that causes INDENT at Program level.

parse_program must raise ParserError.

---

# Unexpected top-level DEDENT

Direct token test is acceptable.

Do not skip it.

---

# Unsupported IF

Source:

```ars
if ready:
    print("yes")
```

must still fail in TASK 027.

Do not implement TASK 029 early.

---

# Malformed middle statement

```ars
a: 1
b:
c: 3
```

must fail.

Do not return partial Program.

---

# Two statements same line

```ars
a: 1 b: 2
```

must fail.

---

# Unsupported indexing inside Program

```ars
values[0]
next: 10
```

must fail rather than treating `values` as a complete first statement.

---

# Real integration program

Use something like:

```ars
#timeout: 3s
#limit: 10

host: "api.example.com"
ports: 1..100 by 2

healthy: response.code = 200
selected: config.timeout ?? timeout

print(host)
target.tcp(443).open()
```

Verify whole:

```text
SOURCE
 ↓
LEXER
 ↓
TOKENS
 ↓
parse_program()
 ↓
Program(tuple[Statement, ...])
```

---

# Existing regression

Run all current:

```text
lexer
AST
cursor
expression
statement
```

tests.

Do not alter established grammar behavior.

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

- Block AST;
- Suite AST;
- nested statement lists;
- INDENT consumption;
- DEDENT consumption;
- IF;
- ELIF;
- ELSE;
- FUNC;
- RETURN;
- FOR;
- LOOP;
- BREAK;
- CONTINUE;
- COLLECT;
- EXCEPT;
- WHEN;
- validator;
- interpreter;
- scopes;
- runtime execution;
- parser recovery.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. `parse_program()` exists.
2. it returns Program.
3. Program statements are ordered and immutable.
4. empty source produces empty Program.
5. blank lines are skipped.
6. comment-only lines create no statements.
7. leading/trailing NEWLINEs are handled.
8. multiple top-level statements parse.
9. final newline is optional.
10. `parse_statement()` still owns one statement only.
11. `parse_statement()` still does not consume NEWLINE.
12. `parse_program()` owns top-level NEWLINE consumption.
13. Program finishes at EOF.
14. top-level INDENT/DEDENT are not silently skipped.
15. blocks remain unsupported.
16. malformed statements fail the whole parse.
17. no parser recovery is implemented.
18. full existing test suite passes.
19. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact Program/newline parsing behavior.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## NEWLINE ownership

Confirm:

```text
parse_statement → does not consume NEWLINE
parse_program   → consumes top-level NEWLINE separators
```

## Program behavior

Confirm empty/blank/comment-only/multi-statement/final-newline cases.

## Statement ordering

Confirm order is preserved in immutable Program.statements.

## Unsupported structure

Confirm:

- INDENT/DEDENT blocks remain unimplemented;
- IF remains unimplemented;
- parser recovery remains unimplemented.

## Ambiguities

Report any ARS 0.0.1 ambiguity around:

- multiple blank lines;
- comment-only line handling;
- Program source position;
- final NEWLINE requirements.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
EXPRESSION PARSER ✅

STATEMENTS
├── assignment ✅
├── constant declaration ✅
└── expression statement ✅

PROGRAM / TOP-LEVEL NEWLINES ✅

BLOCKS / INDENT / DEDENT ❌
CONTROL FLOW ❌
INTERPRETER ❌
```

## Next milestone

`Parser: block statement lists with INDENT/DEDENT`

Do not implement it.
