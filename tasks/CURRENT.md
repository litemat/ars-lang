# TASK 015 — AST foundation

## Goal

Create the foundational Abstract Syntax Tree model for ARS 0.0.1.

This milestone introduces the basic AST type hierarchy and the first expression/literal nodes.

It does NOT implement parsing.

After this task the architecture becomes:

```text
ARS source
    ↓
Lexer
    ↓
Tokens
    ↓
[Parser not implemented yet]
    ↓
ARS AST model
```

The AST model must exist independently before parser implementation begins.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- AST / grammar / literals sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- `docs/grammar/GRAMMAR.md` if it already contains relevant current grammar decisions
- `ars/tokens.py`
- existing `ars/ast.py`
- lexer integration tests only where needed to understand currently available literal categories

Do NOT study or implement parser behavior beyond what is required to design these nodes.

Current implementation target remains:

```text
ARS 0.0.1
```

Do not implement requirements from ARS 0.0.2 or ARS 0.0.3.

---

# Architectural principle

The AST belongs to ARS.

It must NOT be represented using Python's built-in:

```python
ast.AST
```

and it must NOT be a Python source AST.

ARS source will eventually be interpreted directly from ARS nodes.

Do not generate Python source.

Do not call:

```python
eval(...)
exec(...)
compile(...)
```

Do not make AST nodes wrappers around Python AST nodes.

---

# AST must be independent from lexer internals

`ars/ast.py` should not require `Lexer` or mutable lexer state.

Avoid storing `Token` objects directly as the semantic representation of AST nodes.

The future parser will translate:

```text
Token
  ↓
AST node
```

For example:

```text
IDENT token
    ↓
Identifier
```

and:

```text
NUMBER token
    ↓
NumberLiteral
```

The AST should store the information needed after parsing, not depend permanently on lexical tokens.

---

# Required base hierarchy

Create the following conceptual hierarchy:

```text
Node
├── Statement
└── Expression
    ├── Identifier
    └── Literal
        ├── NumberLiteral
        ├── StringLiteral
        ├── BooleanLiteral
        ├── NullLiteral
        ├── DurationLiteral
        └── PercentageLiteral
```

Also create:

```text
Program
```

as the root AST node containing top-level statements.

No concrete statement node is required yet.

---

# Node

All AST nodes derive from:

```text
Node
```

A node must carry at least its starting source position:

```text
line
column
```

Both use the same 1-based coordinate convention as lexer tokens.

Conceptually:

```python
Node(
    line=1,
    column=1,
)
```

Do not add end-position/source-span machinery yet.

A future milestone may extend source spans if necessary.

---

# Source position philosophy

AST positions identify where the syntactic construct begins.

Examples:

```ars
443
```

NumberLiteral begins at the `4`.

```ars
"hello"
```

StringLiteral begins at the opening quote.

```ars
server
```

Identifier begins at `s`.

The future parser will obtain these positions from the corresponding starting token.

No parser code is implemented now.

---

# Statement

Create:

```text
Statement
```

as a marker/base AST category deriving from Node.

It represents constructs that can eventually appear in:

```text
Program.statements
```

Examples of future Statement subclasses will include things such as:

```text
assignment
constant declaration
function declaration
return
if
for
loop
break
continue
except
collect-related statements where grammar requires
```

Do NOT implement those subclasses now.

---

# Expression

Create:

```text
Expression
```

as a marker/base AST category deriving from Node.

Future expressions will include:

```text
Identifier
Literal
BinaryExpression
UnaryExpression
CallExpression
MemberExpression
RangeExpression
NullCoalesceExpression
...
```

Only Identifier and basic literals are implemented in this milestone.

---

# Program

Create the AST root:

```text
Program
```

A Program contains an ordered collection of top-level statements.

Preferred representation:

```python
statements: tuple[Statement, ...]
```

rather than a mutable global/shared list.

Example empty program:

```python
Program(
    line=1,
    column=1,
    statements=(),
)
```

Do NOT add parser state, token state, execution state, scope state, diagnostics, or runtime objects to Program.

Program is an AST node only.

---

# Why tuple for statement collections

AST structure should be stable after construction.

Use an immutable sequence such as:

```text
tuple
```

for Program statements.

This avoids the interpreter/validator accidentally rewriting syntax structure in place.

Do not add mutation APIs such as:

```text
program.add_statement(...)
program.remove_statement(...)
```

The parser will eventually construct the complete tuple.

---

# Identifier

Create:

```text
Identifier
```

as an Expression.

Required data:

```text
name: str
line: int
column: int
```

Example:

```ars
server
```

will eventually become conceptually:

```python
Identifier(
    line=1,
    column=1,
    name="server",
)
```

Identifier stores the exact ARS identifier spelling.

Do not normalize case.

---

# Constant identifiers

Do NOT create an expression node corresponding directly to lexical:

```text
CONSTANT_IDENT
```

yet.

Recall ARS syntax:

```ars
#timeout: 3s
```

declares a constant, while references use:

```ars
timeout
```

without `#`.

Therefore the future AST should represent:

```text
#timeout: ...
```

through a constant-declaration statement node, not by treating `#timeout` as an ordinary expression.

That declaration node belongs to a later milestone.

Do NOT implement:

```text
ConstantDeclaration
```

yet.

---

# Literal base

Create:

```text
Literal
```

as a marker/base class deriving from Expression.

It should not itself need to represent every literal through:

```python
Literal(value=...)
```

Instead, preserve distinct ARS literal categories through subclasses.

This allows future validation/interpreter behavior to distinguish:

```text
NUMBER
STRING
BOOLEAN
NULL
DURATION
PERCENTAGE
```

without inspecting arbitrary Python values.

---

# NumberLiteral

Create:

```text
NumberLiteral
```

deriving from Literal.

Required value type:

```python
int | float
```

Examples:

```ars
10
```

conceptually:

```python
NumberLiteral(
    line=1,
    column=1,
    value=10,
)
```

and:

```ars
3.14
```

conceptually:

```python
NumberLiteral(
    line=1,
    column=1,
    value=3.14,
)
```

Do not create separate:

```text
IntegerLiteral
FloatLiteral
```

nodes.

The lexer already uses a single NUMBER token category.

Preserve that design.

---

# StringLiteral

Create:

```text
StringLiteral
```

deriving from Literal.

Value:

```python
str
```

The value represents the already-decoded lexical string value.

Example source:

```ars
"hello\nworld"
```

will eventually produce a StringLiteral whose value contains an actual newline.

Do not re-decode escapes in the AST.

Escape decoding belongs to the lexer and is already implemented.

---

# BooleanLiteral

Create:

```text
BooleanLiteral
```

deriving from Literal.

Value:

```python
bool
```

Examples:

```ars
true
```

→ value `True`

```ars
false
```

→ value `False`

Do not create separate TrueLiteral / FalseLiteral node classes.

---

# NullLiteral

Create:

```text
NullLiteral
```

deriving from Literal.

Its value is always:

```python
None
```

A reasonable representation is:

```python
NullLiteral(
    line=1,
    column=1,
    value=None,
)
```

or a node where `value` defaults to None.

Do not introduce an ARS runtime Null object yet.

Runtime values belong to the interpreter/runtime milestones.

---

# DurationLiteral

Create:

```text
DurationLiteral
```

deriving from Literal.

For now preserve the value representation already produced by the lexer:

```python
str
```

Examples:

```text
"500ms"
"3s"
"5m"
"24h"
"0.5s"
```

Example:

```python
DurationLiteral(
    line=1,
    column=1,
    value="3s",
)
```

Do NOT convert to:

```text
timedelta
milliseconds
Duration runtime class
```

yet.

Runtime conversion belongs to a later stage.

---

# PercentageLiteral

Create:

```text
PercentageLiteral
```

deriving from Literal.

For now value remains the exact lexical representation:

```python
str
```

Examples:

```text
"80%"
"92.5%"
```

Do not convert percentage AST values into:

```text
80
92.5
0.8
0.925
```

yet.

Semantic conversion belongs to runtime/validation.

---

# AST immutability

Prefer immutable AST nodes.

The repository already uses immutable token objects.

Use a consistent lightweight structure such as frozen dataclasses where practical.

Conceptually:

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class Node:
    ...
```

The exact dataclass options may be adapted if Python dataclass inheritance requires a cleaner arrangement.

Important properties:

- no accidental mutation;
- concise value objects;
- useful equality;
- useful repr;
- no custom mutation API.

Do not build an elaborate AST framework.

---

# Keyword-only construction

Keyword-only fields are acceptable and recommended if they make inherited AST construction unambiguous.

Example:

```python
Identifier(
    line=4,
    column=8,
    name="server",
)
```

is clearer than relying on positional ordering across several inherited dataclasses.

Do not over-engineer constructors manually unless necessary.

---

# No semantic validation inside nodes

AST constructors should not try to validate language semantics.

Do NOT put behavior such as:

```text
Identifier name validation
number range validation
percentage <= 100 validation
duration unit validation
scope lookup
constant checks
```

inside AST node constructors.

Lexer/parser/validator/runtime have separate responsibilities.

The AST represents syntax structure.

---

# No evaluation methods

Do NOT add:

```python
node.evaluate()
node.execute()
node.interpret()
```

The future interpreter owns evaluation.

AST nodes are data.

---

# No visitor framework yet

Do NOT implement:

```text
Visitor
NodeVisitor
accept()
visit_*
```

unless there is already an explicit current-project requirement.

We do not yet know whether validation/interpreter implementation benefits from a visitor abstraction.

Avoid committing to one prematurely.

---

# No serialization framework

Do NOT implement:

```text
to_json()
from_json()
serialize()
deserialize()
```

No AST persistence requirement exists yet.

Dataclass repr/equality is enough.

---

# No token references

Do NOT design nodes like:

```python
Identifier(token=some_token)
```

or:

```python
NumberLiteral(token=...)
```

as their primary representation.

The AST should remain usable after lexical token objects are no longer relevant.

Line/column and semantic node fields are enough for this milestone.

---

# No source text copies

Do NOT attach the complete ARS source string to every node.

That would duplicate memory and create unnecessary coupling.

Only starting:

```text
line
column
```

are required currently.

---

# No end spans yet

Do NOT add:

```text
end_line
end_column
offset
length
span
```

unless the current ARS 0.0.1 specification explicitly requires them now.

The existing lexer only guarantees line/column starts.

A future diagnostics milestone may add richer spans deliberately.

---

# Recommended implementation shape

`ars/ast.py` may conceptually contain:

```python
@dataclass(...)
class Node:
    line: int
    column: int


@dataclass(...)
class Statement(Node):
    pass


@dataclass(...)
class Expression(Node):
    pass


@dataclass(...)
class Program(Node):
    statements: tuple[Statement, ...]


@dataclass(...)
class Identifier(Expression):
    name: str


@dataclass(...)
class Literal(Expression):
    pass


@dataclass(...)
class NumberLiteral(Literal):
    value: int | float


@dataclass(...)
class StringLiteral(Literal):
    value: str


@dataclass(...)
class BooleanLiteral(Literal):
    value: bool


@dataclass(...)
class NullLiteral(Literal):
    value: None = None


@dataclass(...)
class DurationLiteral(Literal):
    value: str


@dataclass(...)
class PercentageLiteral(Literal):
    value: str
```

This is conceptual guidance, not code that must be copied verbatim.

Keep the actual implementation idiomatic and compatible with the project.

---

# Important dependency direction

Preserve this dependency direction:

```text
tokens.py
    ↓
future parser
    ↓
ast.py
```

The AST does not need to know how the Lexer works.

Avoid:

```text
ast.py -> lexer.py
```

There should be no circular dependency.

---

# Public API

The node classes should be directly importable from:

```python
ars.ast
```

Example:

```python
from ars.ast import Identifier, NumberLiteral, Program
```

Do not introduce a complex AST package hierarchy yet.

One focused:

```text
ars/ast.py
```

module is sufficient at the current project size.

---

# Tests

Add focused tests under:

```text
tests/
```

Prefer:

```text
tests/ast/test_ast_foundation.py
```

Create the directory if necessary.

Do not put AST construction tests inside lexer tests.

---

# Required tests

## Node position

Construct an AST node and verify:

```text
line
column
```

are preserved exactly.

---

## Identifier

Construct:

```python
Identifier(
    line=2,
    column=5,
    name="server",
)
```

Verify:

```text
name == "server"
line == 2
column == 5
```

Verify it is an:

```text
Expression
Node
```

---

## Identifier case preservation

Verify:

```text
server
Server
SERVER
```

remain distinct values when constructed.

AST must not normalize names.

---

## NumberLiteral integer

Construct a NumberLiteral with:

```python
10
```

Verify the value remains integer 10.

---

## NumberLiteral float

Construct with:

```python
3.14
```

Verify the value remains a float.

---

## StringLiteral

Construct a decoded value such as:

```python
"hello\nworld"
```

Verify the actual newline is preserved.

The AST must not re-escape or re-decode it.

---

## BooleanLiteral

Verify both:

```python
True
False
```

can be represented.

---

## NullLiteral

Verify its value is:

```python
None
```

---

## DurationLiteral

Construct:

```python
DurationLiteral(
    line=1,
    column=1,
    value="3s",
)
```

Verify exact value preservation.

---

## PercentageLiteral

Construct:

```python
PercentageLiteral(
    line=1,
    column=1,
    value="92.5%",
)
```

Verify exact value preservation.

---

## Literal hierarchy

Verify all literal node classes are instances/subclasses of:

```text
Literal
Expression
Node
```

as appropriate.

---

## Statement hierarchy

No concrete production Statement subclass is required yet.

It is sufficient to verify the class hierarchy itself.

If a concrete instance is needed for a Program test, define a tiny test-only Statement subclass.

Do NOT add a meaningless production AST node just to satisfy tests.

---

## Empty Program

Construct:

```python
Program(
    line=1,
    column=1,
    statements=(),
)
```

Verify:

```text
statements == ()
```

---

## Program preserves statement order

If using test-only Statement objects:

```text
first
second
third
```

verify Program preserves their tuple order exactly.

---

## Program collection is tuple

Verify Program uses an immutable tuple-like statement collection according to the chosen implementation.

Do not silently convert it into a global/shared mutable list.

---

## Equality

If dataclasses are used, verify structurally equivalent nodes compare equal.

Example:

```python
Identifier(line=1, column=1, name="x")
```

equals another node with identical fields.

This is useful for future parser tests.

---

## Inequality

Nodes with different names/values/positions should compare unequal where dataclass semantics naturally imply this.

---

## Immutability

If frozen dataclasses are used, verify modifying:

```text
name
value
line
column
statements
```

fails rather than mutating the tree.

Use normal dataclass behavior.

Do not implement a custom mutation-protection system.

---

## repr usefulness

A strict formatting contract is NOT required.

But verify normal representation contains enough information for debugging if appropriate.

Do not build a custom AST printer.

---

# Lexer regression

Run the entire existing test suite.

AST additions must not change lexer behavior.

The existing completed:

```text
SOURCE → LEXER → TOKENS
```

layer must remain green.

---

# Explicitly out of scope

Do NOT implement:

- Parser;
- token cursor;
- parser errors;
- statement parsing;
- expression parsing;
- Pratt parsing;
- precedence;
- Assignment;
- ConstantDeclaration;
- ExpressionStatement;
- FunctionDeclaration;
- ReturnStatement;
- IfStatement;
- ForStatement;
- LoopStatement;
- BreakStatement;
- ContinueStatement;
- Collect;
- Except;
- When guards;
- BinaryExpression;
- UnaryExpression;
- CallExpression;
- MemberExpression;
- RangeExpression;
- NullCoalesceExpression;
- lists;
- dictionaries;
- scopes;
- validator;
- interpreter;
- runtime values;
- WARN;
- networking;
- concurrency;
- f-strings.

Do not implement the next milestone.

---

# Avoid speculative AST nodes

Do not add every node mentioned in the ARS specification in one pass.

The AST will grow incrementally alongside parser milestones.

This task exists specifically to prevent a large speculative AST implementation.

Implement only the nodes explicitly required here.

---

# Completion criteria

The task is complete when:

1. Node exists.
2. Statement exists.
3. Expression exists.
4. Program exists.
5. Identifier exists.
6. Literal base exists.
7. NumberLiteral exists.
8. StringLiteral exists.
9. BooleanLiteral exists.
10. NullLiteral exists.
11. DurationLiteral exists.
12. PercentageLiteral exists.
13. all nodes preserve starting line/column.
14. names and literal values are preserved correctly.
15. AST is independent from lexer state.
16. AST does not wrap Python AST nodes.
17. AST contains no execution behavior.
18. Program statement ordering is deterministic.
19. focused AST tests pass.
20. complete existing test suite passes.
21. parser functionality was NOT implemented.

---

# Completion response

Report:

## Implemented

Exact AST types added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Architecture

Confirm that AST nodes are independent data structures and do not depend on parser/interpreter/runtime state.

## Decisions

Only decisions explicitly authorized by this task.

## Ambiguities

Any ARS 0.0.1 AST ambiguity discovered.

## Current pipeline status

Report:

```text
SOURCE → LEXER → TOKENS ✅
AST DATA MODEL (foundation) ✅
PARSER ❌ not implemented yet
```

## Next milestone

`Parser foundation and token cursor`

Do not implement it.
