# ARS — Asynchronous Resilient Scripting

> Experimental async-first scripting language for infrastructure, diagnostics and resilient automation.

ARS is a small programming language being built specifically for infrastructure tooling, system diagnostics, networking, automation and workloads where partial failure is expected rather than exceptional.

The implementation is written in Python, but ARS is **not transpiled to Python** and does not execute source through `eval` or `exec`.

## Status

**Experimental / pre-alpha**

The first executable vertical slice is working:

```text
ARS source
    ↓
Lexer
    ↓
Tokens
    ↓
Parser
    ↓
ARS AST
    ↓
Async Interpreter
    ↓
Runtime / Scope
    ↓
Output
```

Current development target:

```text
ARS 0.0.1
```

## Example

```ars
#target: 20

value: 10
result: value * 2

if result = target:
    print("ARS works:", result)
else:
    print("unexpected:", result)
```

Expected output:

```text
ARS works: 20
```

ARS deliberately uses `:` for assignment and a single `=` for equality:

```ars
value: 10

if value = 10:
    print("equal")
```

Constants are declared with `#`:

```ars
#timeout: 3s
#limit: 100

value: limit
```

References use the ordinary identifier name without `#`.

## Implemented

### Lexer

- identifiers and keywords
- constant identifiers
- numbers
- strings and escapes
- durations
- percentages
- punctuation
- arithmetic and comparison operators
- `??`
- inclusive range syntax
- comments with `--`
- indentation-sensitive `INDENT` / `DEDENT`

### Expressions

- literals
- identifiers
- grouping
- unary `+`, `-`, `not`
- arithmetic
- comparisons
- `and` / `or`
- null coalescing `??`
- ranges
- function calls
- member-access syntax

Examples:

```ars
1 + 2 * 3
not ready
value ?? fallback
1..100
1..100 by 2
response.code
target.tcp(443).open()
```

Member-access syntax is currently parsed into the AST, but member runtime semantics are not implemented yet.

### Statements

```ars
value: 10
#limit: 100
print(value)
```

Supported statement structures include:

- assignment
- constant declaration
- expression statements
- indentation blocks
- `if`
- `elif`
- `else`

### Runtime

The interpreter is asynchronous from the start.

Currently implemented:

- lexical scopes
- mutable bindings
- constant bindings
- Program execution
- literal evaluation
- identifier lookup
- arithmetic
- comparisons
- boolean logic
- null coalescing
- range runtime values
- assignments
- constants
- runtime callables
- built-in `print`
- block execution
- `if / elif / else`

## Async-first architecture

The evaluator API is asynchronous even for currently synchronous operations.

This is intentional.

ARS is designed to eventually support operations such as:

```ars
target.ping()
target.tcp(443).open()
```

without redesigning the entire evaluation stack when asynchronous networking is introduced.

## Language design

ARS owns its syntax tree and runtime model.

The implementation follows:

```text
Source
 ↓
Lexer
 ↓
Tokens
 ↓
Parser
 ↓
ARS AST
 ↓
Validator
 ↓
Interpreter
 ↓
ARS Runtime
 ↓
Python primitives
```

ARS source is not converted into Python source code for execution.

## Development

Requires Python 3.12+.

Create a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the project:

```powershell
pip install -e .
```

For development tests:

```powershell
pip install pytest pytest-asyncio
python -m pytest
```

## Current limitations

Several important ARS 0.0.1 features are still under development.

Not yet implemented at runtime:

- member/object runtime model
- networking primitives
- user-defined functions
- function guards
- loops
- `collect`
- `except`
- ARS `WARN`
- resilient operation propagation
- concurrent I/O
- file/process/HTTP runtime APIs

For example:

```ars
target.tcp(443).open()
```

already has lexer/parser/AST support, but its runtime member/object behavior is not implemented yet.

## Design principles

ARS development currently follows several rules:

- async evaluation from day one
- deterministic behavior before concurrency
- explicit ARS-owned AST
- explicit ARS runtime semantics
- no Python `eval` / `exec`
- small implementation milestones
- tests act as executable language specification
- infrastructure-oriented features build on the core language rather than bypassing it

## Repository structure

```text
ars/
├── ars/
│   ├── lexer.py
│   ├── tokens.py
│   ├── ast.py
│   ├── parser.py
│   ├── interpreter.py
│   └── runtime/
│
├── docs/
│   ├── CURRENT.md
│   ├── IMPLEMENTATION_ORDER.md
│   └── specs/
│
├── tasks/
│   ├── CURRENT.md
│   └── DONE.md
│
├── tests/
├── examples/
├── AGENTS.md
└── pyproject.toml
```

## Roadmap

The next runtime milestone is the ARS object/member model, enabling runtime semantics for expressions such as:

```ars
response.code
target.ping()
target.tcp(443).open()
```

Further ARS 0.0.1 work will add functions, iteration, resilience primitives and infrastructure-oriented runtime capabilities.

---

ARS is currently an experimental language implementation and its syntax/runtime behavior may change before a stable release.
