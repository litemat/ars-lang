# ARS — Codex Project Instructions

## Project identity

ARS stands for **Asynchronous Resilient Scripting**.

ARS is a specialized scripting language for:

- infrastructure diagnostics;
- networking;
- systems automation;
- DevOps-style inspection;
- concurrent I/O;
- resilient scripts that continue through partial failures;
- structured operational reporting.

The implementation is currently experimental/pre-alpha.

The first implementation uses **Python as the runtime implementation language**.

Python is an implementation detail. ARS semantics must NOT simply become Python semantics.

---

# Source of truth

The language specifications are stored in:

- `docs/specs/ARS_0.0.1.md`
- `docs/specs/ARS_0.0.2.md`
- `docs/specs/ARS_0.0.3.md`

Current implementation target:

`ARS 0.0.1`

Read:

`docs/CURRENT.md`

before making architectural changes.

IMPORTANT:

Do NOT automatically implement features from later specifications.

`0.0.2` and `0.0.3` describe future language evolution.

They may be consulted to avoid architectural dead ends, but their features MUST NOT leak into the current implementation unless the active task explicitly requires them.

Implementation order is defined by:

`docs/IMPLEMENTATION_ORDER.md`

Current task is defined by:

`tasks/CURRENT.md`

---

# Core philosophy

ARS is NOT Python syntax with different keywords.

ARS is its own language.

The implementation pipeline is:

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
ARS runtime
    ↓
Python runtime primitives
```

Do NOT implement ARS by translating source code into Python source and calling `exec()`.

Do NOT use Python AST as the public ARS AST.

ARS must have its own:

- tokens;
- AST nodes;
- runtime values;
- scopes;
- control-flow semantics;
- WARN semantics;
- concurrency semantics.

---

# Fundamental syntax rules

These are architectural laws unless the specification explicitly changes them.

## Assignment

ARS uses:

```ars
value: 10
```

for assignment.

## Comparison

ARS uses:

```ars
value = 10
```

for equality comparison.

Never replace this with Python-style assignment semantics.

---

# Constants

A constant is declared using `#`:

```ars
#timeout: 3s
```

The name is subsequently referenced normally:

```ars
print(timeout)
```

Reassignment of a constant is an ARS error.

---

# Blocks

ARS uses indentation-based blocks.

Example:

```ars
if status = 200:
    print('healthy')
```

The lexer must eventually emit:

```text
NEWLINE
INDENT
DEDENT
```

Indentation is language syntax, not formatting.

---

# Runtime architecture

The interpreter API should be asynchronous from the beginning.

Preferred architectural shape:

```python
async def evaluate(node, scope):
    ...
```

However:

**initial implemented semantics are sequential.**

Do not add concurrency before the sequential semantics are proven correct.

This prevents rewriting the interpreter when asynchronous networking is added later.

---

# Ranges

ARS ranges are first-class language values.

Examples:

```ars
1..1000
2..1000 by 2
```

Ranges are inclusive unless the active specification explicitly says otherwise.

Therefore:

```ars
1..3
```

represents:

```text
1, 2, 3
```

Do not blindly expose Python `range()` semantics.

---

# Functions

ARS functions are language-level objects.

Example:

```ars
func double(value):
    return value * 2
```

Function calls must create ARS scopes.

Python function locals are not ARS scopes.

---

# Control flow

`return`, `break`, and `continue` are interpreter control-flow operations.

Internal Python exceptions/signals may be used to unwind the interpreter implementation, for example:

```text
ReturnSignal
BreakSignal
ContinueSignal
```

These are implementation details.

They are NOT ARS runtime errors.

---

# collect

`collect` is an ARS language feature.

Example:

```ars
func even(numbers) for.sync number in numbers:
    collect number if number % 2 = 0
```

It is not equivalent to Python `yield`.

Do not implement generators unless a later specification explicitly introduces generators.

---

# WARN philosophy

WARN is one of the defining features of ARS.

A WARN represents a structured operational failure.

Example conceptual value:

```text
WARN {
    kind
    operation
    target
    message
    cause
}
```

WARN is an ARS VALUE.

WARN is not simply a Python exception.

An expected operational failure may produce:

```text
WARN.Timeout
WARN.ConnectionRefused
WARN.HostNotFound
WARN.PermissionDenied
WARN.FileNotFound
WARN.GuardRejected
```

Internal Python exceptions may be caught and converted into an ARS WARN.

---

# WARN propagation

If an expression operates on a WARN and the operation has no special recovery semantics, the same WARN normally propagates.

Conceptually:

```ars
response: request()
users: response.data
first: users[0]
```

If `response` is `WARN.Timeout`, `users` and `first` must not cause Python `AttributeError` or `TypeError`.

The original WARN propagates.

---

# except

ARS `except` catches WARN.

It does NOT mean:

```text
catch false
catch null
catch any arbitrary falsy value
```

Example:

```ars
response:
    fetch(url)
    except {}
```

The fallback is evaluated only when the left expression results in WARN.

Inside an `except:` block, the current WARN is available through:

```ars
warn
```

Do not expose Python exception objects as the ARS `warn` value.

---

# when

A function guard:

```ars
func inspect(target)
    when condition:

    ...
```

does NOT make the function conditionally exist.

The function always exists.

When its guard fails, invocation produces:

```text
WARN.GuardRejected
```

This allows:

```ars
inspect(target) except fallback
```

to behave consistently.

---

# Concurrency philosophy

ARS eventually provides concurrent I/O by default for ordinary I/O iteration.

But concurrency must be:

- bounded;
- structured;
- deterministic by default;
- cancellable;
- owned by a parent scope.

Never implement:

```text
one item = one unbounded thread
```

Sequential functionality must be implemented first.

`for.sync` is implemented before concurrent `for`.

Concurrent execution is a later milestone.

---

# Low-level before high-level

The language evolves bottom-up.

Implement:

```text
core syntax
→ evaluator
→ scopes
→ ranges
→ loops
→ WARN
→ except
→ when
→ objects/methods
→ networking
→ concurrency
→ collections
→ CheckResult/audit
→ declarative resources
```

Do not implement `service`, `audit`, `disk`, `systemd`, or other 0.0.2/0.0.3 abstractions before their prerequisite core runtime exists.

High-level ARS features must be implemented using existing lower-level semantics wherever possible.

---

# Implementation rules for Codex

Work on exactly ONE task at a time.

The active task is in:

`tasks/CURRENT.md`

Before editing code:

1. Read this `AGENTS.md`.
2. Read `docs/CURRENT.md`.
3. Read `tasks/CURRENT.md`.
4. Read only the specification sections relevant to the active task.
5. Inspect existing implementation and tests.

Do NOT start implementing the next milestone.

Do NOT opportunistically refactor unrelated files.

Do NOT add syntax merely because it appears useful.

Do NOT invent unspecified semantics.

If the specification is ambiguous:

- do not silently choose;
- report the ambiguity;
- identify the smallest decision required;
- do not modify the specification without an explicit task.

---

# Scope discipline

A task should normally touch only the minimum files required.

Example:

Lexer token task:

```text
ars/tokens.py
ars/lexer.py
tests/lexer/*
```

It should NOT also implement:

```text
parser
AST interpreter
networking
WARN
audit
```

unless explicitly required.

---

# Tests are executable specification

Every implemented language feature must have tests.

At minimum test:

- normal behavior;
- boundaries;
- malformed input;
- interactions with already implemented features.

Tests should describe ARS semantics rather than Python implementation details.

Prefer tests such as:

```text
source -> expected tokens
source -> expected AST
source -> expected value
source -> expected ARS error
```

Avoid tests that unnecessarily depend on internal class layout.

---

# Regression rule

Before completing a task:

Run the entire currently available test suite.

A task is not complete if:

- new tests fail;
- existing tests regress;
- implementation contradicts the current specification.

---

# Dependency policy

Prefer Python standard library for the language core.

Do not add new runtime dependencies without an explicit reason.

Never add parser frameworks such as ANTLR/Lark merely for convenience unless the active task explicitly changes the parser strategy.

Current intended parser strategy:

```text
recursive descent for statements
+
Pratt parser for expressions
```

---

# Error quality

Errors are part of the language implementation.

Every token should eventually carry source location information:

```text
file
line
column
span
```

Parser and validation errors should be able to report the offending location.

Avoid throwing raw implementation errors such as:

```text
IndexError
KeyError
AttributeError
AssertionError
```

to ARS users.

---

# Git discipline

Keep changes small enough to review.

One conceptual feature should correspond to one focused change.

Do not rewrite working code merely for stylistic preference.

Do not modify specification files unless the active task explicitly requires specification changes.

---

# Completion response

When finishing a task, report only:

## Implemented

What was actually added.

## Files changed

Exact files modified.

## Tests

Commands run and their results.

## Decisions

Any implementation decisions made that were already authorized by the specification.

## Blockers / ambiguities

Anything requiring a language-design decision.

## Next milestone

Name the next milestone only.

Do NOT implement it until explicitly requested.

---

# Current principle

Correctness of language semantics is more important than feature count.

A tiny ARS interpreter with well-defined behavior is better than a large interpreter containing speculative features.
