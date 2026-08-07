# TASK 004 — Lexer: identifiers and keywords

## Goal

Implement lexical recognition of ARS identifiers and reserved keywords.

This task implements ONLY:

- ordinary identifiers;
- reserved keyword recognition;
- boolean/null keyword recognition through the existing token model.

Do not implement constants beginning with `#`, numbers, strings, punctuation, operators, member access, system flags, indentation, parser functionality, or runtime functionality.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant identifier/keyword sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all existing lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement requirements from ARS 0.0.2 or ARS 0.0.3.

---

# Existing lexer behavior

The lexer currently supports:

- source traversal;
- 1-based line/column tracking;
- horizontal whitespace skipping;
- LF newlines;
- CRLF newlines;
- NEWLINE;
- EOF;
- `--` line comments;
- temporary `LexerError` for unsupported characters.

Preserve all existing behavior.

---

# Identifier syntax

For this milestone, ordinary ARS identifiers follow:

```text
[A-Za-z_][A-Za-z0-9_]*
```

Examples of valid identifiers:

```ars
server
timeout
node1
db_primary
_internal
HTTP2
a
_
```

Identifiers are case-sensitive.

Therefore these are distinct:

```text
server
Server
SERVER
```

Do not perform case normalization.

---

# Identifier token

An ordinary identifier must emit:

```text
TokenType.IDENT
```

with its source text as the token value.

Example source:

```ars
server
```

Expected token conceptually:

```python
Token(
    TokenType.IDENT,
    "server",
    line=1,
    column=1,
)
```

followed by EOF.

---

# Keywords

Use the existing keyword table from:

```text
ars/tokens.py
```

Do not duplicate the keyword list inside `lexer.py`.

The lexer should scan an identifier-like word first, then determine whether it is a reserved keyword using the existing keyword lookup.

Conceptually:

```text
scan identifier text
       ↓
keyword_type(text)
       ↓
keyword token OR IDENT
```

---

# Reserved keywords currently defined

The current token model already contains keywords such as:

```text
func
return
when

if
elif
else

for
in
by
loop
break
continue
collect

except

and
or
not
is

true
false
null
```

Do not add new keywords unless they are already explicitly required by the current ARS 0.0.1 specification and token model.

In particular, do NOT introduce later-version resource words merely because they appear in future specifications.

Words such as:

```text
service
disk
systemd
audit
parallel
http
tcp
log
```

must remain ordinary identifiers unless the current token model/specification explicitly defines them as keywords.

---

# Boolean and null values

The existing token model uses dedicated token types:

```text
TRUE
FALSE
NULL
```

When the source contains:

```ars
true
false
null
```

emit their dedicated token types.

Token values should represent their eventual semantic literal values consistently:

```python
true  -> True
false -> False
null  -> None
```

Do not merely store the strings `"true"`, `"false"`, `"null"` if the existing token-model conventions already establish semantic values.

This decision should remain consistent with existing token tests.

---

# Keyword values

For structural language keywords such as:

```ars
func
return
if
for
except
```

use a consistent token value policy.

Preferred behavior:

```python
Token(TokenType.FUNC, "func", ...)
Token(TokenType.RETURN, "return", ...)
```

unless the existing specification or implementation defines another representation.

Do not invent semantic objects for structural keywords.

---

# Case sensitivity

Keywords are lowercase and case-sensitive.

Therefore:

```ars
func
```

is a keyword.

But:

```ars
Func
FUNC
True
TRUE
Null
```

are ordinary identifiers.

Do NOT normalize them to lowercase.

---

# Identifier boundaries

The lexer must stop scanning an identifier when the next character cannot belong to the identifier.

Examples:

```text
"abc def"
```

must produce two identifiers separated by skipped whitespace.

```text
"abc\n"
```

must produce:

```text
IDENT("abc")
NEWLINE
EOF
```

A comment immediately following whitespace must continue to work:

```text
"abc -- comment\n"
```

must produce:

```text
IDENT("abc")
NEWLINE
EOF
```

No comment token is emitted.

---

# Digits inside identifiers

Digits are allowed after the first character.

Valid:

```ars
server1
http2
node123
a1b2
```

Invalid as an identifier start:

```text
1server
```

Numbers themselves are NOT implemented in this milestone.

Therefore input beginning with a digit should still produce the current temporary unsupported-input behavior rather than silently becoming an identifier.

Do not implement number literals yet.

---

# Underscores

Underscores are valid both:

- as the first identifier character;
- inside an identifier.

Examples:

```ars
_private
db_primary
node_1
_
```

must be recognized as identifiers.

---

# Comments interaction

Existing comment behavior must remain unchanged.

Example:

```ars
server -- target server
```

must tokenize conceptually as:

```text
IDENT("server")
NEWLINE
EOF
```

when a newline follows the comment.

Example:

```ars
server--comment
```

must tokenize as:

```text
IDENT("server")
EOF
```

because once `server` ends, `--` starts a comment.

Do not require whitespace before a comment marker.

---

# Position tracking

Each identifier/keyword token must record the position of its FIRST character.

Example:

```text
"   server"
```

must emit an identifier starting at:

```text
line 1
column 4
```

Example:

```text
"\n  timeout"
```

must emit:

```text
NEWLINE at line 1 column 1
IDENT("timeout") at line 2 column 3
```

EOF position must remain correct.

---

# Recommended implementation shape

A small helper such as:

```python
def _consume_identifier(self) -> Token:
    ...
```

is appropriate.

Small character predicates are also acceptable, for example:

```python
_is_identifier_start(...)
_is_identifier_part(...)
```

Avoid creating a generic scanner framework.

The lexer should remain easy to read.

---

# Longest-match principle

For identifiers, scan the entire valid identifier before keyword classification.

Example:

```ars
ifelse
```

must be:

```text
IDENT("ifelse")
```

NOT:

```text
IF
ELSE
```

Likewise:

```ars
return_value
```

must be one identifier.

Keyword recognition happens only after the complete word has been scanned.

---

# Explicitly out of scope

Do NOT implement:

- `#constant`;
- `CONSTANT_IDENT` scanning;
- `.flag`;
- member access;
- `DOT`;
- numbers;
- floats;
- durations;
- percentages;
- strings;
- f-strings;
- punctuation;
- `:`;
- arithmetic operators;
- comparison operators;
- ranges;
- `??`;
- INDENT;
- DEDENT;
- parser;
- AST;
- validator;
- interpreter;
- runtime;
- WARN;
- networking;
- concurrency;
- declarative resources.

Do not begin the next milestone.

---

# Tests

Add focused tests under:

```text
tests/lexer/
```

Prefer a dedicated file such as:

```text
tests/lexer/test_identifiers.py
```

or another clear structure consistent with the project.

At minimum cover the following.

---

## Basic identifier

Source:

```text
"server"
```

Expected:

```text
IDENT("server")
EOF
```

---

## Identifier with digits

Source:

```text
"node123"
```

Expected:

```text
IDENT("node123")
EOF
```

---

## Identifier with underscore

Sources such as:

```text
"_private"
"db_primary"
"node_1"
"_"
```

must each form one IDENT token.

---

## Multiple identifiers

Source:

```text
"server timeout host"
```

Expected:

```text
IDENT("server")
IDENT("timeout")
IDENT("host")
EOF
```

Verify positions.

---

## Identifier and newline

Source:

```text
"server\ntimeout"
```

Expected:

```text
IDENT("server")
NEWLINE
IDENT("timeout")
EOF
```

Verify all source locations.

---

## Structural keywords

Test every entry already present in:

```text
KEYWORDS
```

The lexer must emit the corresponding dedicated token type.

Do not duplicate a hard-coded second keyword list in tests if the existing `KEYWORDS` mapping can be used safely.

---

## Boolean literals

Source:

```text
"true false"
```

Expected token values:

```text
TRUE(True)
FALSE(False)
EOF
```

---

## Null literal

Source:

```text
"null"
```

Expected:

```text
NULL(None)
EOF
```

---

## Keyword case sensitivity

Source:

```text
"func Func FUNC true True TRUE"
```

Expected conceptually:

```text
FUNC("func")
IDENT("Func")
IDENT("FUNC")
TRUE(True)
IDENT("True")
IDENT("TRUE")
EOF
```

---

## Keyword prefix is not keyword

Source:

```text
"ifelse return_value formatter"
```

Expected:

```text
IDENT("ifelse")
IDENT("return_value")
IDENT("formatter")
EOF
```

---

## Comments after identifiers

Source:

```text
"server -- comment\n"
```

Expected:

```text
IDENT("server")
NEWLINE
EOF
```

---

## Comment without separating whitespace

Source:

```text
"server--comment"
```

Expected:

```text
IDENT("server")
EOF
```

---

## Unsupported numeric start remains unsupported

Source:

```text
"123"
```

must NOT be silently interpreted as an identifier.

Until numeric literals are implemented, it should continue to raise the current lexer-level unsupported-input error.

---

## Regression

Run the complete existing test suite.

All previous:

- token-model;
- lexer-foundation;
- comment

tests must continue to pass.

---

# Completion criteria

The task is complete when:

1. Ordinary identifiers are recognized.
2. Identifier values preserve exact spelling.
3. Identifier positions are correct.
4. Digits work after the first character.
5. Underscores work correctly.
6. Existing keywords emit dedicated token types.
7. `true`, `false`, and `null` have correct literal values.
8. Keywords remain case-sensitive.
9. Keyword prefixes remain ordinary identifiers.
10. Existing comment behavior still works.
11. Numeric literals are NOT implemented.
12. Existing tests pass.
13. New tests pass.
14. No next-stage lexer functionality was implemented.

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

Only decisions authorized by the specification/task.

## Ambiguities

Any language-design ambiguity discovered.

## Next milestone

`Lexer: constant identifiers`

Do not implement it.
