# TASK 030 — Interpreter: foundation and lexical scopes

## Goal

Create the first execution-layer foundation for ARS 0.0.1.

This milestone introduces:

- an asynchronous Interpreter entry point;
- lexical Scope infrastructure;
- runtime bindings;
- parent-scope lookup;
- mutable versus constant binding metadata;
- focused runtime/interpreter errors;
- infrastructure required by later expression/statement evaluation.

This milestone does NOT yet evaluate ARS expressions or statements.

In particular, do NOT implement:

- literal evaluation;
- arithmetic;
- comparisons;
- logical operators;
- null coalescing;
- ranges;
- assignment execution;
- constant declaration execution;
- call execution;
- `print`;
- IF execution;
- WARN;
- concurrency.

The point of TASK 030 is to establish a stable execution architecture before semantics are added.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- interpreter/runtime/scope sections relevant to ARS 0.0.1 in `docs/specs/ARS_0.0.1.md`
- relevant architecture notes in `docs/grammar/GRAMMAR.md` only if they affect AST ownership
- `ars/ast.py`
- `ars/interpreter.py`
- current `ars/runtime/` package
- current interpreter/runtime tests if any
- current parser/AST tests only as needed to understand production node types

Current target remains:

```text
ARS 0.0.1
```

Do not implement ARS 0.0.2/0.0.3 runtime functionality.

---

# Architectural requirement

The execution pipeline remains:

```text
ARS source
    ↓
Lexer
    ↓
Tokens
    ↓
Parser
    ↓
AST
    ↓
Validator
    ↓
Interpreter
    ↓
ARS Runtime
    ↓
Python primitives
```

Do NOT bypass this architecture.

Especially do NOT transpile ARS source into Python and execute it.

Forbidden:

```python
eval(...)
exec(...)
compile(...)
```

for executing ARS source.

The Interpreter consumes ARS AST nodes.

It does NOT consume source text.

---

# Async from day one

The public evaluation entry point must be asynchronous from the start.

Conceptually:

```python
async def evaluate(
    self,
    node: Node,
    scope: Scope | None = None,
) -> object:
    ...
```

Exact return annotation may use a project-local runtime value alias if one already exists.

The important requirement:

```text
Interpreter.evaluate(...) is async
```

even though TASK 030 performs no asynchronous I/O.

Do NOT create a synchronous evaluator that will later need to be redesigned.

---

# Why async now

ARS is intended for:

- networking;
- concurrent I/O;
- process execution;
- infrastructure diagnostics;
- HTTP;
- files;
- resilient operations.

Later expressions such as:

```ars
target.ping()
target.tcp(443).open()
```

may require asynchronous runtime work.

Therefore the evaluation call graph must be async before those features arrive.

---

# Interpreter does not own the event loop

Do NOT call:

```python
asyncio.run(...)
```

inside the Interpreter.

Do NOT create or close event loops.

The caller owns asynchronous execution.

Future CLI code may eventually do something equivalent to:

```python
asyncio.run(interpreter.evaluate(program))
```

but that is NOT part of TASK 030.

---

# New runtime scope infrastructure

Preferred location:

```text
ars/runtime/scope.py
```

Add:

```text
Binding
Scope
```

plus focused scope exceptions.

If the repository already has an established runtime-module naming convention, follow it.

Do not put lexical environment mechanics into AST nodes.

---

# Binding

Create an ARS runtime binding record conceptually equivalent to:

```python
@dataclass(frozen=True, slots=True)
class Binding:
    value: object
    constant: bool = False
```

This represents one resolved runtime name binding.

The exact value type is intentionally broad for TASK 030.

Do NOT create the complete ARS runtime value hierarchy yet.

---

# Why `object` is acceptable for now

Later ARS runtime values will include language-specific behavior such as:

```text
null
WARN
possibly structured runtime objects
```

TASK 030 does not define that system.

Scope should simply be capable of storing an opaque runtime value.

Do not prematurely create dozens of wrapper classes such as:

```text
ArsInteger
ArsFloat
ArsString
ArsBoolean
ArsDuration
ArsPercentage
```

unless they already exist in the repository.

---

# Binding immutability

Binding metadata should behave as a value record.

If a mutable binding receives a new runtime value, Scope may replace its Binding record rather than mutating fields inside a frozen Binding.

This keeps binding state explicit.

---

# Scope

Create a lexical:

```text
Scope
```

with:

```text
parent: Scope | None
local bindings
```

Conceptually:

```text
global scope
    ↑ parent
function/block scope
    ↑ parent
nested scope
```

TASK 030 implements only the mechanism.

It does NOT yet decide which AST constructs create child scopes.

---

# Scope isolation

Every Scope owns its own local binding map.

Two independently created scopes must not share a default mutable dictionary.

Avoid code equivalent to:

```python
def __init__(self, bindings={}):
```

Use a new binding map per Scope instance.

---

# Scope parent

A Scope may optionally have:

```python
parent: Scope | None
```

The root/global Scope has:

```text
parent = None
```

A child Scope refers to its lexical parent.

---

# Child creation

A convenience API such as:

```python
child() -> Scope
```

is appropriate.

Conceptually:

```python
global_scope = Scope()
child_scope = global_scope.child()
```

must result in:

```text
child_scope.parent is global_scope
```

Do not copy all parent bindings into the child.

Lookup follows the parent chain instead.

---

# Local definition primitive

Provide a runtime primitive conceptually equivalent to:

```python
define(
    name: str,
    value: object,
    *,
    constant: bool = False,
) -> None
```

or a clearly named equivalent such as:

```text
define_local
```

A definition belongs to the current Scope only.

---

# Duplicate local definition

Defining the same name twice in the SAME Scope through the low-level definition primitive should fail with a focused Scope error.

Example mechanism:

```python
scope.define("value", 1)
scope.define("value", 2)
```

should raise something conceptually equivalent to:

```text
DuplicateBindingError
```

This is runtime infrastructure behavior.

IMPORTANT:

This does NOT yet mean ARS `value: expression` necessarily uses `define()` every time.

TASK 031 will decide how AssignmentStatement maps onto scope primitives according to the ARS specification.

Do not wire AssignmentStatement to this method in TASK 030.

---

# Parent name does not count as local duplicate

Mechanically, a child Scope may define a name that also exists in its parent:

```text
parent:
    value

child:
    value
```

because duplicate detection is local.

This provides lexical-shadowing capability.

Whether every ARS construct is semantically allowed to shadow a name is a later validator/interpreter policy.

TASK 030 only supplies the mechanism.

---

# Lookup

Provide:

```python
get(name)
```

or an equivalent runtime API.

Lookup order:

```text
current Scope
    ↓ if missing
parent
    ↓
parent
    ↓
...
```

The nearest binding wins.

---

# Undefined names

If lookup reaches the root without finding a binding, raise a focused exception such as:

```text
UndefinedNameError
```

Do NOT return:

```text
None
false
NullLiteral
```

for a missing runtime name.

Undefined name and ARS `null` are fundamentally different concepts.

---

# Resolve binding

A helper such as:

```python
resolve_binding(name) -> Binding
```

is useful.

It should search through lexical parents.

This allows future Interpreter logic to inspect:

```text
binding.value
binding.constant
```

without leaking the mutable bindings dictionary.

---

# Do not expose mutable bindings map

Avoid a public API that lets callers mutate Scope by doing:

```python
scope.bindings["x"] = ...
```

If a read-only/introspection property is needed for tests, return a safe view/copy.

Prefer tests through behavior:

```text
define
get
resolve
rebind
```

rather than direct internal dictionary mutation.

---

# Rebinding primitive

Provide a separate primitive for modifying an EXISTING binding.

Conceptually:

```python
rebind(name: str, value: object) -> None
```

It searches the lexical chain for the nearest existing binding.

This is deliberately separate from:

```text
define
```

because TASK 030 must not yet decide whether AssignmentStatement means:

- declaration only;
- reassignment only;
- define-if-missing;
- update-nearest;
- some combination.

The runtime foundation provides mechanisms; language semantics will choose between them.

---

# Rebind nearest binding

Example:

```text
global:
    value = 1

child:
    rebind("value", 2)
```

should update the nearest resolved mutable binding.

Afterward:

```text
global.get("value") == 2
child.get("value") == 2
```

unless the child has its own local `value`, in which case the child's local binding is the nearest one.

---

# Rebinding undefined name

Calling:

```python
scope.rebind("missing", value)
```

when no lexical binding exists should raise:

```text
UndefinedNameError
```

Do not implicitly define it.

Again, AssignmentStatement policy is deferred.

---

# Constant binding

A definition may carry:

```text
constant=True
```

Example:

```python
scope.define(
    "timeout",
    some_value,
    constant=True,
)
```

`resolve_binding("timeout").constant` must be true.

---

# Constant rebind protection

The low-level `rebind()` primitive must reject modifying a binding marked constant.

Raise a focused runtime/scope error such as:

```text
ConstantReassignmentError
```

Do not silently replace the value.

This gives TASK 031 a clean primitive for constant behavior.

---

# Do not implement constant declaration AST execution yet

Even though Scope supports constant metadata, TASK 030 must NOT yet evaluate:

```ars
#timeout: 3s
```

That belongs to TASK 031.

There should be no visitor/dispatch branch for ConstantDeclaration yet that evaluates its RHS.

---

# Exception hierarchy

Create a small focused hierarchy.

Conceptually:

```text
ScopeError
├── UndefinedNameError
├── DuplicateBindingError
└── ConstantReassignmentError
```

Exact names may follow repository conventions.

Do not create dozens of speculative runtime exception classes.

---

# Error information

Where practical, focused scope errors should retain the relevant name.

Example:

```python
error.name == "timeout"
```

A useful human-readable message is appropriate.

Do not attach parser Tokens to runtime scope errors.

---

# Interpreter foundation

Use:

```text
ars/interpreter.py
```

for the Interpreter unless existing structure requires another location.

Add or complete:

```text
Interpreter
InterpreterError
UnsupportedNodeError
```

or similarly focused names.

---

# Interpreter global scope

Each Interpreter gets a root Scope.

Conceptually:

```python
interpreter = Interpreter()
interpreter.global_scope
```

must exist.

Two default Interpreter instances must NOT share a global Scope.

Bad:

```python
DEFAULT_SCOPE = Scope()
def __init__(self, scope=DEFAULT_SCOPE):
```

Good:

create a fresh Scope when no scope is supplied.

---

# Scope injection

Allow an existing root Scope to be supplied if this can be done cleanly:

```python
scope = Scope()
interpreter = Interpreter(global_scope=scope)
```

Then:

```text
interpreter.global_scope is scope
```

This makes focused runtime testing and future embedding easier.

Do not copy the injected Scope.

---

# Main evaluate API

Implement:

```python
async def evaluate(
    self,
    node: Node,
    scope: Scope | None = None,
) -> object:
```

or equivalent.

If `scope` is omitted:

```text
use interpreter.global_scope
```

If a Scope is supplied:

```text
use that Scope for this evaluation call
```

Do not mutate `self.global_scope` merely because one call uses an explicit child Scope.

---

# TASK 030 does not evaluate production nodes

This milestone deliberately does NOT yet implement actual semantics for:

```text
Program
NumberLiteral
StringLiteral
BooleanLiteral
NullLiteral
Identifier
UnaryExpression
BinaryExpression
AssignmentStatement
ConstantDeclaration
ExpressionStatement
IfStatement
CallExpression
RangeExpression
NullCoalesceExpression
```

Attempting to evaluate one of these before its semantics exists should fail explicitly.

---

# UnsupportedNodeError

The default evaluator path should raise something like:

```text
UnsupportedNodeError
```

containing the unsupported node type.

Do NOT return `None` silently for an unknown node.

Silent fallback would make missing interpreter cases extremely difficult to diagnose.

---

# Future dispatch design

Keep dispatch simple and extensible.

An explicit `isinstance`-based dispatcher is acceptable.

A small private dispatch method is acceptable.

Do NOT introduce a huge visitor framework, metaclass registry, reflection-heavy decorator system, or generated dispatch architecture.

The project explicitly favors incremental implementation.

---

# AST remains passive

Do NOT add:

```python
node.evaluate(...)
node.execute(...)
```

to production AST nodes.

Evaluation belongs to:

```text
Interpreter
```

not AST.

The AST must remain passive syntax data.

---

# No Parser dependency

Interpreter must not run Parser itself.

Do NOT add:

```python
Interpreter.run_source(source)
```

in TASK 030.

It consumes already constructed AST nodes.

Future convenience APIs may compose Lexer/Parser/Interpreter elsewhere.

---

# No Lexer dependency

Likewise Interpreter should not import Lexer merely to execute nodes.

Keep layers separate.

---

# No Python AST

Do not convert ARS AST into:

```python
ast.AST
```

for execution.

The Interpreter evaluates ARS-owned AST directly.

---

# No execution shortcuts

Forbidden approaches include:

```python
eval(source)
exec(source)
compile(source, ...)
```

or generating Python source from ARS AST.

No transpilation-to-Python shortcut.

---

# No Program execution yet

Even though Program AST exists, TASK 030 does not yet loop through its statements.

That begins in TASK 031 when actual core evaluation semantics are introduced.

Calling:

```python
await interpreter.evaluate(program)
```

may currently raise UnsupportedNodeError.

That is intentional.

---

# No literal evaluation yet

Do NOT yet map:

```text
NumberLiteral → int/float
StringLiteral → str
BooleanLiteral → bool
NullLiteral → None
```

TASK 031 owns this semantic layer.

TASK 030 only creates the infrastructure required to do it cleanly.

---

# No Identifier resolution through Interpreter yet

Scope.get exists, but Interpreter must NOT yet implement:

```text
Identifier → scope.get(...)
```

That belongs to TASK 031 with the other core expression semantics.

Tests of Scope lookup should test Scope directly.

---

# No assignment execution yet

Do not implement:

```text
AssignmentStatement → Scope.define/rebind
```

in this milestone.

This is especially important because the exact declaration/reassignment policy needs to be taken from the authoritative ARS 0.0.1 specification during TASK 031.

---

# No constant declaration execution yet

Do not evaluate ConstantDeclaration.

Scope only gains the mechanism:

```text
constant metadata
constant rebind rejection
```

---

# No child scopes automatically created yet

TASK 030 provides:

```text
Scope.child()
```

but Interpreter does not yet decide:

```text
Program → child scope?
Block → child scope?
If branch → child scope?
Function → child scope?
```

Do not attach scope creation to Block evaluation because Block is not evaluated yet.

---

# Scope semantics versus language semantics

Keep this distinction explicit:

```text
Scope mechanism:
    define local binding
    resolve lexical binding
    rebind existing mutable binding
    reject constant rebind

Language policy:
    what `name: expr` means
    when new scopes are created
    whether shadowing is allowed
    constant declaration visibility
```

TASK 030 implements the first category only.

TASK 031 and later tasks implement the second category according to the specification.

---

# No concurrency yet

Although evaluate is async, do NOT introduce:

```text
asyncio.gather
TaskGroup
semaphores
concurrency limits
```

during TASK 030.

Early execution semantics remain sequential.

Concurrency belongs to later language/runtime milestones.

---

# No WARN yet

Do NOT create the full ARS WARN model in this task.

WARN remains a later runtime milestone.

Do not turn ScopeError or InterpreterError into WARN values yet.

These are implementation/runtime failures for the current foundation.

---

# No Python exceptions as ARS values

Likewise do not catch every Python exception and convert it to some provisional ARS value.

That policy belongs to the WARN/resilience milestone.

---

# Runtime package exports

If the project uses:

```text
ars/runtime/__init__.py
```

for public runtime infrastructure exports, expose only the focused types needed here.

For example:

```text
Binding
Scope
ScopeError
...
```

Do not create a huge public runtime facade prematurely.

---

# Tests

Add focused tests, preferably:

```text
tests/runtime/test_scope.py
tests/interpreter/test_interpreter_foundation.py
```

Follow existing test folder conventions if they differ.

Do not delete parser tests.

---

# Scope test — fresh scope

Verify:

```python
scope = Scope()
```

has:

```text
parent is None
```

and no bindings.

---

# Scope test — define and get

Mechanically:

```python
scope.define("value", 10)
```

then:

```python
scope.get("value") == 10
```

---

# Scope test — exact names

Names remain case-sensitive:

```text
value
Value
VALUE
```

can be separate runtime names mechanically.

Do not normalize case.

---

# Scope test — local duplicate

```python
scope.define("value", 1)
scope.define("value", 2)
```

must raise DuplicateBindingError or equivalent.

---

# Scope test — child

Verify:

```python
child = parent.child()
```

uses:

```text
child.parent is parent
```

---

# Scope test — parent lookup

```text
parent defines "value"
child.get("value")
```

must resolve the parent's binding.

---

# Scope test — nearest wins

Example:

```text
root:
    value = 1

child:
    value = 2

grandchild:
    lookup value
```

must resolve:

```text
2
```

from child.

---

# Scope test — undefined name

Lookup of an unknown name must raise focused UndefinedNameError.

Do not return None.

---

# Scope test — constant metadata

Define:

```python
scope.define("limit", 10, constant=True)
```

and verify the resolved Binding is marked constant.

---

# Scope test — rebind mutable

```python
scope.define("value", 1)
scope.rebind("value", 2)
```

must make lookup return 2.

---

# Scope test — rebind parent

```text
parent defines mutable "value"
child.rebind("value", 2)
```

must update the nearest parent binding.

---

# Scope test — nearest rebind

If both child and parent define `value`, a grandchild rebind should modify the nearest lexical binding only.

---

# Scope test — constant rebind

```python
scope.define("limit", 10, constant=True)
scope.rebind("limit", 20)
```

must raise ConstantReassignmentError or equivalent.

Original value remains intact.

---

# Scope test — parent constant rebind

A child attempting to rebind a constant inherited from its parent must also fail.

---

# Scope test — undefined rebind

Rebinding an unresolved name must raise UndefinedNameError.

Do not implicitly define.

---

# Scope test — local shadowing mechanism

Mechanically:

```python
parent.define("value", 1)
child.define("value", 2)
```

must be possible because the duplicate check is local.

Verify:

```text
parent.get("value") == 1
child.get("value") == 2
```

Do NOT claim this test defines the final ARS validator policy on shadowing.

It tests the lexical-scope mechanism only.

---

# Scope test — independent instances

Bindings in:

```python
Scope()
```

must not leak into another:

```python
Scope()
```

---

# Binding test — value object

Verify Binding:

```text
value
constant
```

fields and existing immutability convention.

---

# Interpreter test — fresh global scope

```python
interpreter = Interpreter()
```

must have a root Scope.

---

# Interpreter test — isolated globals

Create:

```python
first = Interpreter()
second = Interpreter()
```

Their global scopes must be different objects.

Bindings added to one do not appear in the other.

---

# Interpreter test — injected global scope

If constructor injection is implemented:

```python
scope = Scope()
interpreter = Interpreter(global_scope=scope)
```

verify identity.

---

# Interpreter test — evaluate is asynchronous

Test through normal pytest async support:

```python
await interpreter.evaluate(node)
```

Do not test implementation details such as private coroutine flags if awaiting behavior is enough.

---

# Interpreter test — unsupported node

Construct an existing AST node whose semantics is deliberately not implemented yet, for example:

```text
NumberLiteral
```

and verify:

```python
await interpreter.evaluate(node)
```

raises:

```text
UnsupportedNodeError
```

or equivalent.

This explicitly proves TASK 030 did not accidentally implement TASK 031.

---

# Interpreter test — unsupported error identifies node type

The error should expose or clearly mention the unsupported production AST class, such as:

```text
NumberLiteral
```

No raw KeyError/AttributeError should leak.

---

# Interpreter test — explicit scope accepted

Create a child Scope and call:

```python
await interpreter.evaluate(node, scope=child)
```

It should still reach the unsupported-node path cleanly without replacing the Interpreter's global Scope.

---

# Parser/interpreter separation test

Do NOT add tests requiring Interpreter to accept source strings.

Interpreter input is AST.

---

# No eval/exec regression

A static/simple source inspection test is optional if the repository already uses this style.

Do not create brittle tests merely to grep Python source.

Architecture review plus focused behavior is sufficient.

---

# Existing regression

Run all existing:

```text
lexer
AST
parser
Program
Block
IF
```

tests.

TASK 030 must not modify parser semantics.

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

- Program execution;
- Block execution;
- If execution;
- literal evaluation;
- Identifier evaluation;
- unary evaluation;
- arithmetic evaluation;
- comparison evaluation;
- logical evaluation;
- range evaluation;
- null coalescing evaluation;
- AssignmentStatement execution;
- ConstantDeclaration execution;
- ExpressionStatement execution;
- CallExpression execution;
- built-in print;
- function declarations;
- return;
- for;
- loop;
- collect;
- except;
- WARN;
- runtime networking;
- files;
- subprocess;
- HTTP;
- concurrency.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. Scope exists.
2. Scope supports an optional lexical parent.
3. Scope supports local definitions.
4. Scope supports lexical lookup.
5. nearest binding wins.
6. undefined lookup raises focused error.
7. duplicate local definition raises focused error.
8. bindings retain constant metadata.
9. mutable existing bindings can be rebound mechanically.
10. constant rebinding is rejected.
11. undefined rebinding is rejected.
12. child Scope creation works.
13. Scope instances are isolated.
14. Interpreter exists.
15. Interpreter owns a fresh global Scope by default.
16. Interpreter can accept an injected global Scope if implemented.
17. `Interpreter.evaluate(...)` is async.
18. unsupported production AST nodes fail explicitly.
19. AST remains passive.
20. Interpreter does not parse source.
21. no Python eval/exec/compile execution shortcut exists.
22. no expression/statement semantics from TASK 031 were implemented.
23. full project test suite passes.
24. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact Scope / Binding / Interpreter foundation.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Scope model

Describe:

```text
Scope
├── local bindings
└── parent
```

and nearest lexical lookup.

## Binding model

Confirm constant metadata exists but AST constant declaration execution is not implemented yet.

## Interpreter API

Confirm the public evaluation path is async from day one.

## Unsupported semantics

Confirm NumberLiteral/Program/etc. still raise UnsupportedNodeError because evaluation begins in TASK 031.

## Architecture

Confirm no:

```text
eval
exec
compile
Python AST transpilation
AST execute/evaluate methods
```

were introduced.

## Ambiguities

Report any ARS 0.0.1 ambiguity involving:

- assignment declaration vs reassignment semantics;
- lexical shadowing;
- which constructs create scopes;
- constant scope/redeclaration behavior.

Do not invent language policy in the Scope mechanism.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
PARSER → AST ✅

INTERPRETER FOUNDATION
├── async evaluator ✅
├── lexical Scope ✅
├── Binding ✅
├── constant metadata ✅
└── actual AST evaluation ❌

CORE EVALUATION ❌
CALLS / PRINT ❌
IF EXECUTION ❌
WARN ❌
```

## Next milestone

`Interpreter: core expression, assignment, constant and Program evaluation`

Do not implement it.
