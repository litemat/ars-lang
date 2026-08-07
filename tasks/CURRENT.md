# TASK 011 — Lexer: punctuation and delimiters

## Goal

Implement basic ARS punctuation and delimiter tokenization.

This milestone adds lexical support for:

```text
:
,
.
(
)
[
]
{
}
```

using the existing token types:

```text
COLON
COMMA
DOT

LPAREN
RPAREN

LBRACKET
RBRACKET

LBRACE
RBRACE
```

Do not implement arithmetic operators, comparison operators, RANGE `..`, NULL_COALESCE `??`, INDENT/DEDENT, parser semantics, AST, or runtime behavior.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant lexer/punctuation sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all existing lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement features from later language versions.

---

# Existing lexer behavior

The lexer currently supports:

- source traversal;
- source positions;
- whitespace;
- LF / CRLF;
- NEWLINE;
- EOF;
- `--` comments;
- identifiers;
- keywords;
- true / false / null;
- constant identifiers;
- integer numbers;
- decimal numbers;
- durations;
- percentages;
- single-quoted strings;
- double-quoted strings;
- string escape sequences.

Preserve all existing behavior.

---

# Required punctuation

Implement the following one-character tokens.

## Colon

Source:

```ars
:
```

→

```text
COLON(":")
```

---

## Comma

Source:

```ars
,
```

→

```text
COMMA(",")
```

---

## Dot

Source:

```ars
.
```

→

```text
DOT(".")
```

IMPORTANT:

Do not confuse standalone DOT with:

```text
decimal point
future RANGE ..
```

Existing numeric rules must remain intact.

---

## Parentheses

```ars
(
)
```

→

```text
LPAREN("(")
RPAREN(")")
```

---

## Brackets

```ars
[
]
```

→

```text
LBRACKET("[")
RBRACKET("]")
```

---

## Braces

```ars
{
}
```

→

```text
LBRACE("{")
RBRACE("}")
```

---

# Token values

For punctuation tokens, preserve the source character as the token value.

Examples:

```python
Token(TokenType.COLON, ":", ...)
Token(TokenType.COMMA, ",", ...)
Token(TokenType.DOT, ".", ...)
```

and similarly for delimiters.

Do not use `None` for punctuation values unless the existing specification explicitly requires that representation.

---

# Position tracking

Token position points to the punctuation character itself.

Example:

```text
"   :"
```

must emit:

```text
COLON
```

at:

```text
line 1
column 4
```

Example:

```text
"\n  ["
```

must emit:

```text
NEWLINE
LBRACKET
EOF
```

with LBRACKET at:

```text
line 2
column 3
```

---

# Colon interaction

This milestone does not implement assignment semantics.

Example:

```ars
host: 'node1'
```

should now lex completely as:

```text
IDENT("host")
COLON(":")
STRING("node1")
EOF
```

The lexer must not know that `:` later means assignment/declaration syntax.

That belongs to the parser.

---

# Constant declaration interaction

Example:

```ars
#timeout: 3
```

should lex as:

```text
CONSTANT_IDENT("timeout")
COLON(":")
NUMBER(3)
EOF
```

Do not implement immutability or declaration semantics.

---

# Function-call-shaped input

Example:

```ars
print('hello')
```

should lex as:

```text
IDENT("print")
LPAREN("(")
STRING("hello")
RPAREN(")")
EOF
```

No call AST or function semantics are implemented in this task.

---

# List-shaped input

Example:

```ars
ports: [22, 80, 443]
```

should lex as:

```text
IDENT("ports")
COLON
LBRACKET
NUMBER(22)
COMMA
NUMBER(80)
COMMA
NUMBER(443)
RBRACKET
EOF
```

Do not construct list values.

---

# Dictionary-shaped input

Example:

```ars
config: {
    ...
}
```

Punctuation should tokenize correctly.

However:

INDENT and DEDENT are NOT implemented yet.

Therefore tests should avoid requiring successful tokenization of indentation-dependent multiline structures if leading indentation would introduce behavior outside this milestone.

A one-line example is appropriate:

```ars
config: {'host', 'api'}
```

if it only exercises current tokens.

Do not implement dictionary semantics.

---

# Dot interaction with identifiers

Example:

```ars
response.data
```

must tokenize as:

```text
IDENT("response")
DOT(".")
IDENT("data")
EOF
```

Do not implement member access semantics.

The parser will later interpret DOT.

---

# Dot interaction with numbers

Existing decimal behavior must remain unchanged.

Source:

```ars
3.14
```

must still produce exactly:

```text
NUMBER(3.14)
EOF
```

NOT:

```text
NUMBER(3)
DOT
NUMBER(14)
```

---

# Standalone dot

Source:

```text
"."
```

must now produce:

```text
DOT(".")
EOF
```

Previously this may have raised LexerError.

That behavior is intentionally replaced by this milestone.

---

# Future RANGE interaction — CRITICAL

ARS later supports:

```ars
1..1000
```

This milestone adds DOT but does NOT add RANGE.

Therefore:

```ars
1..1000
```

may currently tokenize as:

```text
NUMBER(1)
DOT(".")
DOT(".")
NUMBER(1000)
EOF
```

because RANGE does not exist yet at the scanner level.

This temporary behavior is acceptable for TASK 011.

IMPORTANT:

Do not modify numeric scanning so that `1..1000` becomes `NUMBER(1.0)`.

The number scanner must still stop before `..`.

RANGE longest-match behavior will replace `DOT DOT` in a later operator milestone.

---

# Dot inside strings

Existing string behavior remains.

Source:

```ars
'api.example.com'
```

must remain exactly one:

```text
STRING("api.example.com")
```

No DOT tokens are emitted inside strings.

---

# Commas inside strings

Likewise:

```ars
'a,b,c'
```

must remain one STRING token.

---

# Brackets/braces inside strings

Examples:

```ars
'[hello]'
'{status}'
'(test)'
```

must remain STRING content.

Do not recursively tokenize punctuation inside strings.

---

# Comments interaction

Source:

```ars
host: 'api' -- comment
```

with trailing newline must produce:

```text
IDENT
COLON
STRING
NEWLINE
EOF
```

Comment contents remain ignored.

---

# No delimiter balancing in lexer

The lexer does NOT validate balanced delimiters.

For example:

```ars
(
```

still produces:

```text
LPAREN
EOF
```

The lexer must not raise an error because `)` is missing.

Likewise:

```ars
]
```

is lexically valid as:

```text
RBRACKET
EOF
```

Delimiter matching belongs to parser/validator stages.

---

# No contextual punctuation behavior

Punctuation tokens are purely lexical.

Examples:

```text
::
,,,
(((
]]]
{}[]
```

should tokenize as their corresponding token sequences.

Do not add parser-like restrictions.

---

# Recommended implementation shape

A small mapping is appropriate:

```python
SINGLE_CHAR_TOKENS = {
    ":": TokenType.COLON,
    ",": TokenType.COMMA,
    ".": TokenType.DOT,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
}
```

The exact location/name may differ.

Avoid a large chain of duplicated `elif` statements if a simple mapping keeps the lexer clearer.

However, do not over-engineer a generic token registry.

---

# Scanner priority

Existing higher-level token scanners must remain higher priority where necessary.

Examples:

```text
3.14
```

must be scanned by the NUMBER logic before standalone DOT can interfere.

Strings must consume punctuation internally.

Comments must consume their contents.

Constant identifiers remain unchanged.

A reasonable conceptual order is:

```text
whitespace/newline
comments
strings
constant identifiers
identifiers/keywords
numbers + duration/percentage
single-character punctuation
unsupported input
```

Follow the existing implementation if its order already provides equivalent semantics.

---

# Explicitly out of scope

Do NOT implement:

- `+`
- `-`
- `*`
- `/`
- `%` as modulo operator
- `=`
- `!=`
- `<`
- `<=`
- `>`
- `>=`
- `..` RANGE
- `??`
- unary operators
- parser precedence
- member access AST
- function call AST
- list AST
- dictionary AST
- INDENT
- DEDENT
- parser
- AST
- validator
- interpreter
- runtime
- WARN
- networking
- concurrency.

Do not begin the next milestone.

---

# Tests

Add focused tests under:

```text
tests/lexer/
```

Prefer:

```text
tests/lexer/test_punctuation.py
```

At minimum cover the following.

---

## Every punctuation token

Tokenize:

```text
":,.()[]{}"
```

Expected:

```text
COLON
COMMA
DOT
LPAREN
RPAREN
LBRACKET
RBRACKET
LBRACE
RBRACE
EOF
```

Verify token values and positions.

---

## Assignment-shaped source

Source:

```ars
host: 'node1'
```

Expected:

```text
IDENT("host")
COLON(":")
STRING("node1")
EOF
```

---

## Constant-shaped source

Source:

```ars
#timeout: 3
```

Expected:

```text
CONSTANT_IDENT("timeout")
COLON
NUMBER(3)
EOF
```

---

## Function-call-shaped source

Source:

```ars
print('hello')
```

Expected:

```text
IDENT("print")
LPAREN
STRING("hello")
RPAREN
EOF
```

---

## List-shaped source

Source:

```ars
ports: [22, 80, 443]
```

Expected token sequence:

```text
IDENT
COLON
LBRACKET
NUMBER
COMMA
NUMBER
COMMA
NUMBER
RBRACKET
EOF
```

Verify values.

---

## Member-access-shaped source

Source:

```ars
response.data
```

Expected:

```text
IDENT("response")
DOT
IDENT("data")
EOF
```

---

## Decimal regression

Source:

```ars
3.14
```

must remain:

```text
NUMBER(3.14)
EOF
```

---

## Future range compatibility

Source:

```ars
1..1000
```

RANGE is NOT implemented yet.

Expected temporary behavior is acceptable as:

```text
NUMBER(1)
DOT
DOT
NUMBER(1000)
EOF
```

Verify especially that the first token is NUMBER(1), not NUMBER(1.0).

Do not implement RANGE in this task.

---

## Punctuation inside string

Source:

```ars
'api.example.com:443/path'
```

must remain one STRING token.

---

## Delimiters inside string

Source:

```ars
'[a, b, {c}]'
```

must remain one STRING.

---

## Comment interaction

Source:

```ars
host: 'api' -- comment\n
```

must produce:

```text
IDENT
COLON
STRING
NEWLINE
EOF
```

---

## Unbalanced delimiter is lexical

Source:

```text
"("
```

must produce:

```text
LPAREN
EOF
```

without lexer failure.

---

## Closing delimiter alone

Source:

```text
"]"
```

must produce:

```text
RBRACKET
EOF
```

---

## Position tracking

Source:

```text
"  [1, 2]"
```

verify exact positions for:

```text
LBRACKET
NUMBER
COMMA
NUMBER
RBRACKET
EOF
```

---

## Regression

Run the full test suite.

All existing milestones must remain green.

---

# Completion criteria

The task is complete when:

1. `:` works.
2. `,` works.
3. standalone `.` works.
4. parentheses work.
5. brackets work.
6. braces work.
7. punctuation token values preserve source characters.
8. positions are correct.
9. decimal NUMBER behavior remains unchanged.
10. string/comment behavior remains unchanged.
11. lexer does not attempt delimiter balancing.
12. RANGE is not implemented.
13. operators are not implemented.
14. full test suite passes.
15. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

What was added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Decisions

Only decisions authorized by this task/specification.

## Ambiguities

Any specification ambiguity discovered.

## Next milestone

`Lexer: operators and longest-match tokenization`

Do not implement it.
