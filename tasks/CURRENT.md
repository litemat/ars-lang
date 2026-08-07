# TASK 013 — Lexer: INDENT and DEDENT

## Goal

Implement indentation-sensitive block tokenization for ARS 0.0.1.

ARS uses indentation to represent block structure.

Example:

```ars
if ready:
    print('yes')

print('done')
```

must lex conceptually as:

```text
IF
IDENT
COLON
NEWLINE

INDENT
IDENT
LPAREN
STRING
RPAREN
NEWLINE

DEDENT
IDENT
LPAREN
STRING
RPAREN
NEWLINE

EOF
```

This task implements lexical indentation structure only.

Do NOT implement parser blocks, `if` semantics, functions, AST nodes, validation, or runtime behavior.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- indentation/block/lexer sections of `docs/specs/ARS_0.0.1.md`
- `ars/tokens.py`
- `ars/lexer.py`
- all current lexer tests

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement later-version language features.

---

# Existing lexer behavior

The lexer already supports:

- source traversal;
- 1-based line/column tracking;
- horizontal whitespace;
- LF / CRLF;
- NEWLINE;
- EOF;
- `--` comments;
- identifiers;
- keywords;
- booleans/null;
- constant identifiers;
- numbers;
- durations;
- percentages;
- single/double strings;
- string escapes;
- punctuation/delimiters;
- arithmetic operators;
- comparisons;
- RANGE;
- NULL_COALESCE;
- longest-match operator behavior.

Preserve all existing behavior.

---

# Fundamental indentation model

The lexer maintains an indentation stack.

Initial state:

```text
[0]
```

Each significant source line has a leading indentation width.

When indentation increases relative to the active level:

```text
new > current
```

push the new width and emit:

```text
INDENT
```

When indentation decreases:

```text
new < current
```

pop indentation levels and emit one:

```text
DEDENT
```

for each removed level.

The final indentation width must match an indentation level already present in the stack.

Example widths:

```text
0
4
8
4
0
```

produce:

```text
INDENT
INDENT
DEDENT
DEDENT
```

---

# Indentation width is not fixed to four spaces

Do NOT require exactly four spaces per block.

These are both lexically valid indentation structures:

```ars
if ready:
  print('yes')
```

and:

```ars
if ready:
      print('yes')
```

provided subsequent lines consistently return to previously established indentation levels.

ARS block structure depends on relative indentation levels, not a mandatory four-space unit.

Style conventions may recommend four spaces later, but that is not lexer semantics.

---

# Leading tabs

For ARS 0.0.1, leading block indentation uses spaces only.

A tab occurring in the indentation prefix of a significant line is invalid.

Example:

```text
"\tprint('x')"
```

must raise a lexer-level indentation error.

Do NOT implement tab-stop expansion.

Do NOT treat a tab as 1, 4, or 8 indentation spaces.

This keeps indentation semantics deterministic.

A tab encountered after non-indentation content has started may continue to follow the existing horizontal-whitespace behavior.

---

# Significant line

Indentation changes are evaluated only for a significant logical source line.

A significant line contains a real token after its leading whitespace.

Examples:

```ars
    print('hello')
```

is significant.

But:

```text

```

is blank and must not affect indentation.

And:

```ars
        -- comment only
```

is comment-only and must not affect indentation.

---

# Blank lines

Blank physical lines do NOT alter indentation state.

Example:

```ars
if ready:
    print('a')


    print('b')
```

The blank lines between the two `print` statements must NOT produce:

```text
DEDENT
INDENT
```

Both print statements remain in the same lexical indentation level.

Existing physical NEWLINE behavior should remain consistent.

If the lexer currently emits NEWLINE for blank lines, preserve that behavior.

Do not redesign NEWLINE semantics in this milestone.

---

# Comment-only lines

Comment-only lines do NOT alter indentation state.

Example:

```ars
if ready:
    print('a')

-- top-looking comment by whitespace semantics
    print('b')
```

More importantly:

```ars
if ready:
    print('a')
        -- deeply indented comment
    print('b')
```

The comment line must not introduce an INDENT.

Its indentation is ignored for block-stack purposes.

Similarly:

```ars
if ready:
    print('a')
-- comment
print('done')
```

the actual DEDENT is determined by the next significant line, not by the comment line itself.

At EOF, normal EOF dedent handling still applies.

---

# Leading whitespace before comment

Example:

```text
"        -- comment\n"
```

must not emit INDENT or DEDENT solely because the comment has eight leading spaces.

The comment remains ignored according to existing comment semantics.

Its physical newline may still emit NEWLINE according to existing lexer behavior.

---

# INDENT position

INDENT is a structural token with no literal source lexeme.

Use:

```python
Token(
    TokenType.INDENT,
    None,
    line=...,
    column=...,
)
```

unless existing project conventions strongly establish a different structural-token value.

Preferred position:

- line = significant line where indentation begins;
- column = 1.

The indentation width itself is internal lexer state, not necessarily the token value.

---

# DEDENT position

DEDENT is also structural.

Use:

```python
Token(
    TokenType.DEDENT,
    None,
    line=...,
    column=...,
)
```

Preferred source position:

- current significant line;
- column = 1.

For EOF-generated DEDENT tokens, use the current EOF source position consistently.

Do not invent source characters for DEDENT.

---

# Invalid dedent

A dedent must return to a previously established indentation width.

Example:

```text
0
4
8
2
```

is invalid because `2` was never an active indentation level.

Conceptual source:

```ars
if a:
    if b:
        print('x')
  print('y')
```

must raise a lexer-level indentation error.

Do NOT silently create a new indentation level while dedenting.

Do NOT interpret this as:

```text
DEDENT
INDENT
```

The indentation structure is malformed.

---

# Indentation error

Prefer a focused lexer-level exception such as:

```python
class IndentationLexerError(LexerError):
    ...
```

or another small project-consistent diagnostic type.

It should retain at least:

```text
line
column
```

and ideally:

```text
actual indentation width
expected active indentation levels
```

Do not expose raw:

```text
IndexError
AssertionError
```

from stack handling.

---

# First significant line

Initialize the lexer conceptually at indentation level:

```text
0
```

If the first significant line begins indented:

```ars
    print('hello')
```

the lexer may emit:

```text
INDENT
...
DEDENT
EOF
```

The lexer should NOT decide whether top-level indentation is syntactically valid.

That belongs to the parser/validator.

The lexer only reports indentation structure.

---

# Multiple indentation levels

Example:

```ars
if a:
    if b:
        print('x')
    print('y')
print('z')
```

must conceptually contain:

```text
IF ... NEWLINE
INDENT

IF ... NEWLINE
INDENT

IDENT ... NEWLINE

DEDENT
IDENT ... NEWLINE

DEDENT
IDENT ... EOF
```

The exact surrounding tokens follow existing lexer rules.

---

# Multiple DEDENTs before one line

Example:

```ars
if a:
    if b:
        if c:
            print('x')
print('done')
```

Before:

```ars
print('done')
```

the lexer must emit THREE DEDENT tokens.

Do not collapse them into one token.

Each nesting level produces one DEDENT.

---

# EOF closes indentation scopes

When EOF is reached, all indentation levels above zero must be closed.

Example:

```ars
if ready:
    print('yes')
```

with no trailing newline must end conceptually with:

```text
...
DEDENT
EOF
```

Example with two active nesting levels must emit:

```text
DEDENT
DEDENT
EOF
```

before EOF.

EOF itself remains exactly one token.

---

# EOF after trailing newline

This must also close active indentation levels correctly.

Example:

```ars
if ready:
    print('yes')

```

must still emit the required DEDENT before EOF.

Do not require another significant line to trigger final dedentation.

---

# Blank lines before EOF

Trailing blank lines do not create indentation levels.

Example:

```ars
if ready:
    print('yes')


```

must eventually close the one active block and emit:

```text
DEDENT
EOF
```

without phantom INDENT tokens.

---

# Comments before EOF

Example:

```ars
if ready:
    print('yes')
    -- final comment
```

must close the active block at EOF.

The comment indentation does not alter the stack.

---

# Delimiter nesting

Indentation inside open grouping delimiters does NOT create INDENT/DEDENT.

Track grouping depth for:

```text
(
[
{
```

and their corresponding closing delimiters.

Example:

```ars
ports: [
    22,
    80,
    443
]
```

must NOT create an indentation block merely because list elements are visually indented.

Conceptually:

```text
IDENT
COLON
LBRACKET
NEWLINE
NUMBER
COMMA
NEWLINE
NUMBER
COMMA
NEWLINE
NUMBER
NEWLINE
RBRACKET
EOF
```

with NO INDENT/DEDENT caused by the list formatting.

---

# Parenthesized continuation

Likewise:

```ars
print(
    'hello',
    'world'
)
```

must not produce block INDENT/DEDENT inside the parentheses.

Grouping indentation is formatting, not block structure.

---

# Braces

The same suppression applies inside:

```text
{ ... }
```

This is important because braces may represent literal/declarative structures in ARS.

Do not treat visual indentation inside braces as colon-style indentation blocks.

---

# Grouping depth is lexical support only

The lexer may track delimiter nesting depth solely for indentation suppression.

Do NOT perform delimiter balancing validation in this task.

Existing lexer behavior permits unmatched delimiters lexically.

For example:

```text
(
```

must still tokenize LPAREN without immediately raising an unmatched-delimiter lexer error.

If EOF occurs while grouping depth is nonzero, do not introduce new delimiter validation unless explicitly required.

Parser/validator will eventually diagnose malformed grouping.

---

# Closing delimiters and nesting state

When valid corresponding closing punctuation is encountered, indentation suppression state should return appropriately.

Keep this implementation minimal.

Do not build a parser-level delimiter tree.

If exact matching of delimiter kinds would unnecessarily introduce validation semantics, a simple grouping-depth mechanism is acceptable provided normal well-formed input behaves correctly.

---

# NEWLINE inside grouping

Do not redesign NEWLINE behavior.

If physical line endings currently emit:

```text
NEWLINE
```

continue emitting them inside grouping delimiters.

This milestone suppresses only INDENT/DEDENT generation inside grouping.

Example:

```ars
[
    1,
    2
]
```

may still contain NEWLINE tokens.

Parser handling of such newlines belongs to a later milestone.

---

# Colon does not directly create INDENT

The lexer does NOT inspect whether the previous line ended in:

```text
:
```

before emitting INDENT.

Indentation is purely structural.

For example:

```text
foo
    bar
```

may lex with an INDENT.

Whether that indentation is syntactically legal is parser territory.

Do not put grammar knowledge into the lexer.

---

# Strings do not affect indentation

Whitespace inside strings remains string content.

Example:

```ars
"    hello"
```

does not interact with indentation state.

Escaped newlines:

```ars
"hello\nworld"
```

also do not create physical line starts or indentation changes.

---

# Comments do not affect grouping or indentation

Contents inside comments are ignored exactly as before.

Characters such as:

```text
(
[
{
)
]
}
```

inside comments must not affect delimiter depth.

---

# Strings do not affect grouping depth

Delimiter-looking characters inside strings are ordinary text.

Example:

```ars
"[{()}]"
```

must not affect indentation suppression state.

---

# Scanner state

A reasonable lexer implementation may add state such as:

```python
self._indent_stack = [0]
self._at_line_start = True
self._group_depth = 0
```

Names may differ.

Avoid globals.

Each Lexer instance owns its own state.

---

# Recommended line-start flow

Conceptually, when at the beginning of a physical line and group depth is zero:

```text
count leading spaces

inspect next meaningful source content

if line is blank:
    do not alter indent stack

if line is comment-only:
    do not alter indent stack

otherwise:
    compare indentation width to indent_stack[-1]

    greater:
        push
        emit INDENT

    equal:
        nothing

    smaller:
        pop and emit DEDENT until matching level

        if no exact level matches:
            indentation error

then lex the normal tokens on the line
```

Do not force this exact internal structure if the existing lexer can implement the same semantics more cleanly.

---

# Structural tokens may require pending token queue

Because one source position may produce several DEDENT tokens before the next lexical token, it is acceptable to introduce a small internal pending-token queue/list.

Example:

```text
indent 12 -> indent 0
```

may need:

```text
DEDENT
DEDENT
DEDENT
```

before scanning the first real token on the new line.

Keep such machinery lexer-local and simple.

---

# Do not regress comments

Existing:

```ars
-- comment
```

must still remain a comment.

Leading-space comment:

```ars
        -- comment
```

must remain a comment with no indentation transition caused by that line.

---

# Do not regress operator longest-match

Indentation changes must not affect:

```text
--
..
<=
>=
!=
??
```

or existing literal scanning.

---

# Explicitly out of scope

Do NOT implement:

- parser blocks;
- suite parsing;
- `if` AST;
- `func` AST;
- scope semantics;
- function semantics;
- syntax validation after `:`;
- required indentation after `:`;
- top-level unexpected-indent errors;
- delimiter matching validation;
- parser;
- AST;
- Pratt parser;
- validator;
- interpreter;
- runtime;
- WARN;
- networking;
- concurrency;
- f-strings.

Do not begin the next milestone.

---

# Tests

Add focused tests under:

```text
tests/lexer/
```

Prefer:

```text
tests/lexer/test_indentation.py
```

At minimum cover all cases below.

---

## One indentation level

Source:

```ars
if ready:
    print('yes')
print('done')
```

Verify exactly one INDENT and one DEDENT.

---

## Nested indentation

Source:

```ars
if a:
    if b:
        print('x')
    print('y')
print('z')
```

Verify two INDENT tokens and two corresponding DEDENT tokens in correct positions.

---

## Multiple DEDENTs

Source:

```ars
if a:
    if b:
        if c:
            print('x')
print('done')
```

Verify three consecutive DEDENT tokens before the final `print`.

---

## Arbitrary consistent indentation width

Test with two spaces:

```ars
if ready:
  print('yes')
print('done')
```

and/or six spaces.

The lexer must not require exactly four.

---

## Invalid dedent

Source with indentation widths conceptually:

```text
0
4
8
2
```

must raise indentation-level lexer error.

---

## Blank line inside block

Example:

```ars
if ready:
    print('a')

    print('b')
```

must not create DEDENT/INDENT around the blank line.

---

## Multiple blank lines

Same behavior for several consecutive blank lines.

---

## Comment-only line inside block

Example:

```ars
if ready:
    print('a')
        -- comment
    print('b')
```

The comment indentation must not emit INDENT.

---

## Comment-only line with lower indentation

A comment line with fewer leading spaces must not itself trigger block closure.

Dedentation occurs when the next significant line requires it or at EOF.

---

## Comment at EOF

Example:

```ars
if ready:
    print('a')
    -- comment
```

must still emit final DEDENT before EOF.

---

## EOF without final newline

Source:

```ars
if ready:
    print('yes')
```

must end with:

```text
DEDENT
EOF
```

---

## EOF with final newline

Equivalent source with final LF must also close block correctly.

---

## CRLF

Indentation must behave identically with:

```text
\r\n
```

line endings.

---

## Leading tab rejection

A significant line beginning with a tab used as indentation must raise the indentation lexer error.

Do not expand tabs.

---

## Tab after content

Preserve existing horizontal whitespace behavior where a tab occurs after a token rather than as leading block indentation.

---

## First-line indentation

Source:

```ars
    print('hello')
```

may lex as:

```text
INDENT
IDENT
LPAREN
STRING
RPAREN
DEDENT
EOF
```

depending on final NEWLINE presence.

Do not reject merely because it begins indented.

---

## Multiline list suppresses indentation

Source:

```ars
ports: [
    22,
    80,
    443
]
```

must contain no INDENT/DEDENT caused by the list continuation.

---

## Multiline call suppresses indentation

Source:

```ars
print(
    'one',
    'two'
)
```

must contain no INDENT/DEDENT caused by continuation indentation.

---

## Multiline braces suppress indentation

Source:

```ars
data: {
    'one',
    'two'
}
```

must not produce block INDENT/DEDENT merely because contents are indented.

---

## Real block after grouping closes

Example:

```ars
ports: [
    22,
    80
]

if ready:
    print('yes')
```

The list formatting must create no INDENT, while the `if` body must create exactly one.

---

## Group symbols inside string

Source:

```ars
"[{()}]"
```

must not affect group-depth/indentation state.

---

## Group symbols inside comment

A comment containing delimiters must not affect grouping state.

---

## NEWLINE regression

Physical blank/comment/grouped lines should preserve the project's existing NEWLINE policy.

Do not change it as a side effect of indentation support.

---

## Operator/literal regression

Verify existing behavior remains correct for at least:

```ars
1..1000
92.5%
value ?? null
status >= 500
'hello\nworld'
```

---

## Full regression

Run:

```text
python -m pytest
```

All existing lexer tests must remain green.

---

# Completion criteria

The task is complete when:

1. INDENT is emitted on indentation increase.
2. DEDENT is emitted on indentation decrease.
3. Multiple DEDENTs work.
4. arbitrary consistent space indentation widths work.
5. invalid unmatched dedents fail lexically.
6. blank lines do not affect indentation stack.
7. comment-only lines do not affect indentation stack.
8. EOF closes all remaining indentation levels.
9. LF and CRLF work consistently.
10. leading indentation tabs are rejected.
11. indentation is suppressed inside `()`, `[]`, `{}`.
12. strings/comments do not affect grouping depth.
13. lexer does not validate whether indentation is grammatically expected.
14. existing lexer functionality does not regress.
15. full test suite passes.
16. no parser functionality was implemented.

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

Only decisions explicitly authorized by this task.

## Ambiguities

Any language-design ambiguity discovered.

## Next milestone

`Lexer: complete integration and debug token output`

Do not implement it.
