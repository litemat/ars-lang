# TASK 017 — Parser: primary literals and identifiers

## Goal

Implement the first real ARS grammar transformation:

```text
Token
    ↓
Expression AST node
```

This milestone parses ONLY basic primary expressions:

```text
IDENT
NUMBER
STRING
TRUE
FALSE
NULL
DURATION
PERCENTAGE
```

into the AST nodes already created by TASK 015.

Examples:

```ars
server
10
3.14
"hello"
true
false
null
3s
92.5%
```

This task does NOT implement:

- operators;
- unary expressions;
- binary expressions;
- parentheses/grouping;
- function calls;
- member access;
- ranges;
- null coalescing;
- assignments;
- statements;
- blocks;
- Program parsing.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- primary-expression/literal sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- `docs/grammar/GRAMMAR.md` only where relevant
- `ars/tokens.py`
- `ars/ast.py`
- `ars/parser.py`
- existing parser cursor tests
- existing AST foundation tests

Current target remains:

```text
ARS 0.0.1
```

Do not implement features from ARS 0.0.2 or ARS 0.0.3.

---

# Existing architecture

Completed layers:

```text
SOURCE
   ↓
LEXER
   ↓
TOKENS
```

and:

```text
AST DATA MODEL
```

Parser infrastructure currently provides token navigation such as:

```text
current
peek
advance
check
match
expect
is_at_end
ParserError
```

Preserve all existing cursor semantics.

---

# Goal of this parser milestone

Implement a parser primitive conceptually equivalent to:

```python
parse_primary() -> Expression
```

The exact method may be private:

```python
_parse_primary()
```

if that better matches the current Parser architecture.

Do not create a fake complete `parse()` method merely to expose this functionality.

The method consumes exactly one primary expression from the current token position and returns the corresponding AST node.

---

# Required mapping

Implement these transformations:

```text
IDENT
    ↓
Identifier

NUMBER
    ↓
NumberLiteral

STRING
    ↓
StringLiteral

TRUE / FALSE
    ↓
BooleanLiteral

NULL
    ↓
NullLiteral

DURATION
    ↓
DurationLiteral

PERCENTAGE
    ↓
PercentageLiteral
```

No other token type is a primary expression in this milestone.

---

# Identifier

Token:

```python
Token(
    TokenType.IDENT,
    "server",
    line=2,
    column=5,
)
```

must become:

```python
Identifier(
    line=2,
    column=5,
    name="server",
)
```

The parser must preserve:

- exact name spelling;
- line;
- column.

Do not normalize case.

---

# Identifier case sensitivity

These tokens remain distinct:

```text
server
Server
SERVER
```

The parser must produce Identifier nodes preserving those exact names.

No symbol lookup occurs during parsing.

---

# CONSTANT_IDENT is NOT an expression

The lexer has:

```text
CONSTANT_IDENT
```

for declarations such as:

```ars
#timeout: 3s
```

Do NOT parse:

```text
CONSTANT_IDENT("timeout")
```

as:

```text
Identifier("timeout")
```

in this milestone.

`CONSTANT_IDENT` belongs to future constant-declaration statement parsing.

References to constants use normal:

```ars
timeout
```

and therefore arrive as IDENT.

If `parse_primary()` sees CONSTANT_IDENT, it must fail with ParserError like any other unsupported expression-start token.

---

# NumberLiteral

NUMBER tokens already contain:

```python
int | float
```

values.

Example integer token:

```python
Token(
    TokenType.NUMBER,
    10,
    line=1,
    column=1,
)
```

becomes:

```python
NumberLiteral(
    line=1,
    column=1,
    value=10,
)
```

Example decimal token:

```python
Token(
    TokenType.NUMBER,
    3.14,
    line=1,
    column=1,
)
```

becomes:

```python
NumberLiteral(
    line=1,
    column=1,
    value=3.14,
)
```

Do not reparse the number from source text.

Do not convert float to int.

Do not introduce IntegerLiteral / FloatLiteral.

---

# StringLiteral

STRING token value is already decoded by the lexer.

Example source:

```ars
"hello\nworld"
```

produces a STRING token containing an actual newline character.

The parser must simply transfer that value into:

```text
StringLiteral
```

Do NOT:

- decode escapes again;
- inspect the original quote delimiter;
- preserve raw string source;
- call Python string decoding helpers.

Example:

```python
StringLiteral(
    line=1,
    column=1,
    value="hello\nworld",
)
```

---

# BooleanLiteral

Tokens:

```text
TRUE
FALSE
```

map to:

```text
BooleanLiteral
```

with values:

```python
True
False
```

respectively.

Example:

```ars
true
```

→

```python
BooleanLiteral(
    line=1,
    column=1,
    value=True,
)
```

Do not create separate TrueLiteral / FalseLiteral classes.

---

# NullLiteral

Token:

```text
NULL
```

maps to:

```text
NullLiteral
```

with:

```python
value=None
```

Example:

```python
NullLiteral(
    line=1,
    column=1,
    value=None,
)
```

Do not create an ARS runtime Null object.

Runtime representation is not parser responsibility.

---

# DurationLiteral

Token:

```text
DURATION
```

currently contains the exact lexical value:

```text
"500ms"
"3s"
"0.5s"
"5m"
"24h"
```

The parser must preserve that exact value.

Example:

```python
Token(
    TokenType.DURATION,
    "3s",
    line=1,
    column=1,
)
```

→

```python
DurationLiteral(
    line=1,
    column=1,
    value="3s",
)
```

Do NOT convert it to:

```text
milliseconds
seconds
timedelta
runtime Duration
```

yet.

---

# PercentageLiteral

Token:

```text
PERCENTAGE
```

currently preserves values such as:

```text
"80%"
"92.5%"
```

Transfer the exact token value into:

```text
PercentageLiteral
```

Example:

```python
PercentageLiteral(
    line=1,
    column=1,
    value="92.5%",
)
```

Do not convert it to numeric percentages or ratios.

---

# Source positions

Every AST node gets its starting source position directly from the consumed token.

Example:

```text
Token:
NUMBER(443), line=4, column=9
```

must become:

```text
NumberLiteral:
line=4
column=9
value=443
```

Do not use Parser cursor position after consumption to determine AST location.

Capture/use the token that represents the expression.

---

# Consumption semantics

Successful primary parsing consumes exactly one token.

Example stream:

```text
NUMBER(10)
NEWLINE
EOF
^
```

After:

```python
node = parser.parse_primary()
```

the resulting node is NumberLiteral(10), and current token becomes:

```text
NEWLINE
```

Do NOT consume NEWLINE.

---

# Failure semantics

If the current token cannot begin one of the supported primary expressions, parsing fails.

Examples:

```text
PLUS
MINUS
LPAREN
COLON
NEWLINE
INDENT
DEDENT
EOF
CONSTANT_IDENT
FUNC
IF
```

must not be consumed as primaries.

Raise:

```text
ParserError
```

with useful source position.

A diagnostic conceptually similar to:

```text
Expected expression, found PLUS at line 1, column 1
```

is appropriate.

Exact wording may follow existing ParserError style.

---

# Failed parse does not consume

This invariant is important.

Given:

```text
PLUS NUMBER EOF
^
```

calling primary parsing must:

1. raise ParserError;
2. leave current token as PLUS.

Do not consume invalid input before reporting failure.

This will matter for future parser alternatives.

---

# EOF primary error

Calling primary parsing while current token is:

```text
EOF
```

must raise ParserError at the EOF source position.

Do not:

- return None;
- return NullLiteral;
- create an empty expression;
- produce IndexError.

EOF is not an expression.

---

# NEWLINE is not primary

NEWLINE must remain visible grammar structure.

Given:

```text
NEWLINE
NUMBER
EOF
```

calling parse_primary at NEWLINE must fail.

Do not automatically skip NEWLINE inside primary parsing.

Statement/program parsing will decide when newlines may be consumed.

---

# INDENT and DEDENT are not primary

Likewise:

```text
INDENT
DEDENT
```

must never be silently skipped by primary parsing.

Block grammar will own them later.

---

# Keywords are not identifiers

Do not turn arbitrary keyword tokens into Identifier.

For example:

```text
FUNC
IF
RETURN
FOR
AND
OR
NOT
IS
```

are not Identifier expressions merely because their token values contain strings.

The only keyword-shaped tokens supported in this milestone are literal keywords:

```text
TRUE
FALSE
NULL
```

---

# `by`, `in`, etc. remain keywords

Do not parse:

```text
BY
IN
WHEN
EXCEPT
```

as identifiers.

Reserved words remain reserved.

---

# No grouping yet

Even though lexer supports:

```text
LPAREN
RPAREN
```

do NOT implement:

```ars
(10)
```

as a primary expression yet.

LPAREN should cause primary parsing failure in TASK 017.

Grouping belongs to a dedicated future expression-parser milestone.

This is intentional.

---

# No unary expressions

Source:

```ars
-10
```

lexes as:

```text
MINUS
NUMBER(10)
```

Do NOT parse it yet.

At MINUS, primary parsing must fail.

Unary operators belong to expression parsing.

Do not manufacture:

```text
NumberLiteral(-10)
```

inside Parser.

---

# No binary expressions

Do NOT parse:

```ars
1 + 2
```

as a combined expression yet.

If primary parsing begins at NUMBER(1), it consumes only NUMBER(1).

Current token then becomes PLUS.

That is correct.

---

# No range parsing

Example:

```ars
1..10
```

tokens:

```text
NUMBER
RANGE
NUMBER
```

Primary parsing consumes only the first NUMBER.

Do not construct RangeExpression.

---

# No null coalescing

Example:

```ars
value ?? fallback
```

primary parsing consumes only:

```text
IDENT("value")
```

and leaves:

```text
NULL_COALESCE
```

for a future expression parser.

---

# No member access

Example:

```ars
response.data
```

primary parsing consumes only:

```text
IDENT("response")
```

and leaves:

```text
DOT
```

Do not construct MemberExpression.

---

# No function call

Example:

```ars
print("hello")
```

primary parsing consumes only:

```text
IDENT("print")
```

and leaves:

```text
LPAREN
```

Call expression parsing belongs later.

---

# No list literal

Lexer supports brackets, but TASK 017 does NOT define:

```ars
[1, 2, 3]
```

as an AST expression.

Do not add ListLiteral now.

LBRACKET must fail when directly passed to primary parsing.

---

# No object/dictionary literal

Do not parse:

```text
{
}
```

into any AST structure.

---

# Recommended implementation shape

Keep the implementation explicit.

A simple structure conceptually like:

```python
token = self.current()

if token.type is TokenType.IDENT:
    self.advance()
    return Identifier(...)

if token.type is TokenType.NUMBER:
    self.advance()
    return NumberLiteral(...)

...
```

is perfectly acceptable.

A small mapping may also be used if it remains readable.

Do not create a generic AST factory framework.

---

# Do not put parsing logic into AST nodes

Avoid:

```python
Identifier.from_token(token)
NumberLiteral.from_token(token)
```

if this begins moving parser responsibility into AST classes.

Parser owns token → AST translation.

AST remains passive data.

---

# Do not modify lexer behavior

All token values required by this milestone are already provided by the lexer.

If primary parsing reveals a lexer bug, report/fix only an actual violation of the existing completed lexer contract.

Do not change lexical syntax as part of this task.

---

# Type assumptions

Parser may rely on lexer token contracts:

```text
IDENT       -> str
NUMBER      -> int | float
STRING      -> str
TRUE        -> True
FALSE       -> False
NULL        -> None
DURATION    -> str
PERCENTAGE  -> str
```

Do not create a large runtime type-validation system inside Parser.

Tests constructing tokens directly should respect those contracts.

---

# ParserError reuse

Reuse the ParserError infrastructure implemented in TASK 016.

Do not introduce:

```text
PrimaryExpressionError
LiteralParserError
```

unless existing architecture clearly demands it.

One parser diagnostic type is sufficient.

---

# Tests

Add focused tests under:

```text
tests/parser/
```

Prefer:

```text
tests/parser/test_primary_expressions.py
```

Do not mix these tests into parser cursor tests.

---

# Required tests

## Identifier

Given IDENT token:

```text
server
```

verify resulting node is:

```text
Identifier
```

with exact:

```text
name
line
column
```

---

## Identifier consumption

Given:

```text
IDENT
NEWLINE
EOF
```

after parsing Identifier, current token must be NEWLINE.

Exactly one token consumed.

---

## Identifier case preservation

Verify:

```text
server
Server
SERVER
```

produce distinct Identifier names.

---

## Integer NumberLiteral

NUMBER with value:

```python
10
```

must produce NumberLiteral whose value is integer 10.

---

## Float NumberLiteral

NUMBER:

```python
3.14
```

must preserve float value.

---

## Number type distinction

Verify:

```python
1
```

remains `int`.

And:

```python
1.0
```

remains `float`.

Do not collapse them.

---

## StringLiteral

STRING token with:

```python
"hello"
```

maps correctly.

---

## Decoded StringLiteral

STRING token containing actual:

```python
"hello\nworld"
```

must be preserved exactly.

No second escape decoding.

---

## TRUE

TRUE token maps to:

```text
BooleanLiteral(True)
```

---

## FALSE

FALSE token maps to:

```text
BooleanLiteral(False)
```

---

## NULL

NULL token maps to:

```text
NullLiteral(None)
```

---

## DurationLiteral

Test at least:

```text
3s
500ms
0.5s
```

Exact lexical value must be preserved.

---

## PercentageLiteral

Test:

```text
80%
92.5%
```

Exact lexical value must be preserved.

---

## Source positions

Use nontrivial source positions such as:

```text
line=7
column=13
```

and verify resulting node retains them exactly.

---

## AST hierarchy

Verify returned objects are:

```text
Expression
Node
```

through the existing AST hierarchy.

Literal results must also be:

```text
Literal
```

where appropriate.

---

## Unsupported PLUS

At:

```text
PLUS
```

primary parsing must raise ParserError.

---

## Unsupported MINUS

MINUS must fail.

This proves negative-number parsing was not implemented accidentally.

---

## Unsupported LPAREN

LPAREN must fail.

This proves grouping was not implemented prematurely.

---

## Unsupported NEWLINE

NEWLINE must fail without being skipped.

---

## Unsupported INDENT

INDENT must fail.

---

## Unsupported DEDENT

DEDENT must fail.

---

## Unsupported keyword

Test at least:

```text
IF
FUNC
RETURN
```

They must not become Identifier nodes.

---

## CONSTANT_IDENT rejected

A CONSTANT_IDENT token must NOT become Identifier.

It must raise ParserError.

---

## EOF rejected

Calling primary parser at EOF must raise ParserError with EOF position.

---

## Failure does not consume

Given:

```text
PLUS
NUMBER
EOF
```

after failed primary parsing:

```text
current == PLUS
```

must still be true.

---

## Only one primary consumed

Given:

```text
NUMBER(1)
PLUS
NUMBER(2)
EOF
```

parsing one primary returns NumberLiteral(1) and leaves current token at PLUS.

Do not parse the binary expression.

---

## Range is not consumed

Given:

```text
NUMBER(1)
RANGE
NUMBER(10)
EOF
```

primary parsing consumes only NUMBER(1).

---

## Member access is not consumed

Given:

```text
IDENT("response")
DOT
IDENT("data")
EOF
```

primary parsing returns Identifier("response") and leaves DOT current.

---

## Call syntax is not consumed

Given:

```text
IDENT("print")
LPAREN
STRING
RPAREN
EOF
```

primary parsing returns Identifier("print") and leaves LPAREN.

---

# Lexer → Parser → AST integration

Add several small integration tests using the real Lexer.

Example:

```ars
443
```

must flow:

```text
source
 ↓
NUMBER token
 ↓
NumberLiteral(443)
```

Example:

```ars
"hello\nworld"
```

must flow to a StringLiteral with decoded newline.

Example:

```ars
92.5%
```

must flow to PercentageLiteral("92.5%").

Example:

```ars
server
```

must flow to Identifier("server").

These tests should demonstrate layer integration without adding full program parsing.

---

# Existing cursor regression

All TASK 016 parser cursor tests must remain green.

Primary parsing should use existing cursor primitives rather than bypassing cursor semantics unnecessarily.

---

# Existing AST regression

All AST foundation tests remain green.

Do not change existing node semantics merely to simplify Parser implementation.

---

# Existing lexer regression

Run the full test suite.

Completed lexical functionality must remain unchanged.

---

# Explicitly out of scope

Do NOT implement:

- complete `parse()`;
- Program parsing;
- statement parsing;
- ExpressionStatement;
- assignment;
- constant declaration;
- parentheses/grouping;
- unary expressions;
- binary expressions;
- arithmetic precedence;
- comparisons;
- boolean operators;
- `is`;
- `in`;
- RangeExpression;
- NullCoalesceExpression;
- CallExpression;
- MemberExpression;
- index expressions;
- lists;
- dictionaries;
- function declarations;
- return;
- if/elif/else;
- for;
- loop;
- break;
- continue;
- collect;
- except;
- when;
- parser recovery;
- validator;
- interpreter;
- runtime;
- WARN;
- networking;
- concurrency.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. IDENT parses to Identifier.
2. NUMBER parses to NumberLiteral.
3. STRING parses to StringLiteral.
4. TRUE/FALSE parse to BooleanLiteral.
5. NULL parses to NullLiteral.
6. DURATION parses to DurationLiteral.
7. PERCENTAGE parses to PercentageLiteral.
8. source positions transfer correctly.
9. exact token values are preserved.
10. successful primary parsing consumes exactly one token.
11. unsupported expression starts raise ParserError.
12. failed primary parsing does not consume.
13. NEWLINE/INDENT/DEDENT remain visible.
14. CONSTANT_IDENT is not treated as Identifier.
15. operators/grouping/postfix syntax are not parsed.
16. Lexer → Parser → AST integration works for individual primaries.
17. full test suite passes.
18. no next-stage expression grammar was implemented.

---

# Completion response

Report:

## Implemented

Exact Token → AST mappings added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Parser behavior

Confirm which primary token types are accepted and that exactly one token is consumed.

## Integration

Confirm representative:

```text
SOURCE → LEXER → TOKEN → PARSER → AST
```

cases tested.

## Decisions

Only decisions authorized by this task.

## Ambiguities

Any primary-expression ambiguity found in ARS 0.0.1.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
AST FOUNDATION ✅
PARSER CURSOR ✅
PRIMARY EXPRESSIONS ✅
FULL EXPRESSION PARSER ❌
STATEMENT PARSER ❌
INTERPRETER ❌
```

## Next milestone

`Parser: grouping and Pratt expression foundation`

Do not implement it.
