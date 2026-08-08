# TASK 032 — Interpreter: CallExpression and built-in print

## Goal

Implement the first ARS runtime callable boundary and execute `CallExpression`.

This milestone adds:

- runtime callable representation;
- `CallExpression` evaluation;
- sequential positional argument evaluation;
- non-callable runtime error;
- interpreter-owned built-in registry;
- built-in `print`;
- injectable output sink for deterministic tests;
- ARS-facing formatting for currently supported runtime values.

After this task, code such as:

```ars
print("hello")
```

and:

```ars
value: 10
print(value)
```

must execute.

Do NOT implement:

- `MemberExpression` evaluation;
- `target.ping()` execution;
- user-defined functions;
- `FunctionDeclaration`;
- `return`;
- `IfStatement` execution;
- `Block` execution;
- named/system `.flags`;
- keyword arguments;
- WARN;
- network/runtime I/O.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant function-call / built-in / output sections of `docs/specs/ARS_0.0.1.md`
- `ars/ast.py`
- `ars/interpreter.py`
- `ars/runtime/scope.py`
- `ars/runtime/values.py`
- TASK 030/031 runtime and interpreter tests
- parser CallExpression tests

Current target remains:

```text
ARS 0.0.1
```

If ARS 0.0.1 explicitly defines built-in names, `print` arity, output formatting, shadowing, or return value differently from this task, follow the authoritative specification and report the difference.

Otherwise use the fallback semantics defined here.

---

# Existing runtime status

Currently implemented:

```text
Interpreter
├── async evaluate ✅
├── lexical Scope ✅
├── Program execution ✅
├── scalar literals ✅
├── Identifier lookup ✅
├── unary arithmetic / not ✅
├── binary arithmetic ✅
├── comparisons ✅
├── and / or short circuit ✅
├── ?? short circuit ✅
├── RangeValue ✅
├── AssignmentStatement ✅
├── ConstantDeclaration ✅
└── ExpressionStatement ✅
```

Still unsupported:

```text
CallExpression
MemberExpression
Block
IfStatement
```

TASK 032 implements only the first of these.

---

# Runtime callable boundary

Introduce a small ARS runtime callable abstraction.

Preferred location:

```text
ars/runtime/callables.py
```

Use a focused representation such as:

```text
RuntimeCallable
BuiltinFunction
```

or equivalent project-consistent naming.

Do NOT create a large function-object hierarchy yet.

---

# RuntimeCallable

A runtime callable needs an asynchronous invocation boundary.

Conceptually:

```python
async def invoke(
    self,
    arguments: tuple[object, ...],
) -> object:
    ...
```

An explicit Protocol or small base abstraction is acceptable.

The important requirements are:

```text
CallExpression does not invoke arbitrary Python callables directly.

ARS runtime owns the callable boundary.

Invocation is async.
```

---

# BuiltinFunction

Create a small runtime value representing an ARS built-in function.

Conceptually:

```python
BuiltinFunction(
    name: str,
    implementation: ...
)
```

The implementation may internally contain a Python callable because this is runtime infrastructure.

The prohibition against Python callables applies to ARS AST representation, not to the implementation of runtime built-ins.

Do NOT store Python callables inside:

```text
CallExpression
Identifier
other AST nodes
```

---

# Async invocation

Built-in invocation must fit the async interpreter call graph.

Preferred conceptual flow:

```text
evaluate CallExpression
    ↓
evaluate callee
    ↓
evaluate arguments sequentially
    ↓
await runtime_callable.invoke(arguments)
```

Do NOT call:

```python
asyncio.run(...)
```

inside the callable layer.

---

# No arbitrary Python-callable bridge

Do NOT make every Python object satisfying:

```python
callable(value)
```

automatically callable from ARS.

For example, this is NOT sufficient:

```python
if callable(value):
    return value(*args)
```

ARS needs an explicit runtime callable boundary.

Only approved ARS runtime callable values should be invokable.

---

# CallExpression evaluation

For:

```ars
f(a, b)
```

evaluation order is:

1. evaluate `f`;
2. evaluate argument `a`;
3. evaluate argument `b`;
4. invoke resulting runtime callable.

Argument order must exactly match source order.

---

# Sequential argument evaluation

Do NOT evaluate arguments concurrently.

Example:

```ars
f(first, second, third)
```

must evaluate:

```text
first
then second
then third
```

Early ARS execution remains deterministic and sequential.

No:

```text
asyncio.gather
TaskGroup
```

yet.

---

# Argument failure stops evaluation

If evaluation of argument 2 fails:

```text
argument 1 evaluated
argument 2 raises
argument 3 NOT evaluated
call NOT invoked
```

Do not continue argument evaluation after an error.

---

# Callee failure

If callee evaluation fails:

```ars
missing_function()
```

the existing UndefinedNameError should propagate.

Do not transform undefined function lookup into NotCallableError.

---

# Non-callable error

Example:

```ars
value: 10
value()
```

must fail with a focused Interpreter error such as:

```text
NotCallableError
```

or equivalent.

The error should identify the runtime value/type meaningfully.

Do not leak:

```text
TypeError: 'int' object is not callable
```

---

# Unsupported MemberExpression remains important

For:

```ars
target.ping()
```

the AST is:

```text
CallExpression
└── callee = MemberExpression(...)
```

TASK 032 evaluates the callee first.

Because MemberExpression remains unsupported, this source must still fail with:

```text
UnsupportedNodeError(MemberExpression)
```

Do NOT special-case member calls in CallExpression.

---

# No MethodCallExpression runtime path

Parser deliberately represents:

```ars
target.ping()
```

through normal composition:

```text
MemberExpression
+
CallExpression
```

Interpreter must preserve that architecture.

Do not introduce a hidden method-call AST/runtime branch.

---

# Built-in registry

Interpreter should have a focused registry of built-in names.

Conceptually:

```text
print → BuiltinFunction(...)
```

Do not scatter:

```python
if name == "print":
```

through Identifier and CallExpression evaluation.

A small mapping is appropriate.

---

# Built-in lookup

If the authoritative ARS 0.0.1 specification defines built-in shadowing/reserved-name behavior, follow it.

Otherwise use this fallback:

```text
Identifier lookup:
    1. lexical Scope
    2. interpreter built-in registry
    3. UndefinedNameError
```

This means an explicit lexical binding may shadow a built-in name mechanically.

Do not silently inject built-ins into user Scope bindings unless the specification explicitly requires that model.

---

# Why keep built-ins outside Scope by default

TASK 030 established that Interpreter may receive an externally supplied global Scope.

Mutating that Scope merely by constructing an Interpreter could create duplicate-binding problems.

A separate interpreter-owned built-in registry avoids surprising mutation of injected scopes.

---

# Existing Identifier behavior

TASK 031 currently resolves:

```text
Identifier → scope.get(name)
```

Extend it minimally so that an undefined lexical name may resolve from built-ins.

Do NOT change normal lexical lookup ordering.

Nearest lexical binding still wins.

---

# Built-in print

Implement:

```text
print
```

as the first built-in runtime callable.

Parser already treats `print` as an ordinary Identifier.

There is no:

```text
PrintStatement
```

and there must never be one merely for this feature.

---

# Basic print

Source:

```ars
print("hello")
```

must produce one output line:

```text
hello
```

and return ARS null:

```text
None
```

at the current runtime layer.

If the specification defines another return value, follow it and report it.

---

# print zero arguments

Fallback semantics:

```ars
print()
```

outputs one empty line and returns None.

If ARS 0.0.1 specifies a different arity, follow the specification.

---

# print multiple arguments

Fallback semantics:

```ars
print("value:", 10)
```

outputs:

```text
value: 10
```

Arguments are separated by exactly one ASCII space.

One output call corresponds to one ARS `print(...)` call.

Do not call the output sink separately for each argument.

---

# Output sink

Do not make tests depend only on patching Python stdout.

Allow Interpreter to receive an output sink.

Conceptually:

```python
Interpreter(
    ...,
    output=...
)
```

The sink may be a synchronous callable:

```text
str → None
```

Example test:

```python
lines = []
interpreter = Interpreter(output=lines.append)
```

Then:

```ars
print("hello")
```

results in:

```python
lines == ["hello"]
```

---

# Default output

When no output sink is supplied, use normal terminal/stdout behavior compatible with Python `print`.

Do not introduce CLI code in this milestone.

Interpreter may use a small default sink internally.

---

# Output sink isolation

Two Interpreter instances may have different output sinks.

Do not use one mutable global sink.

---

# Runtime value formatting

Add a focused runtime formatting helper.

Possible location:

```text
ars/runtime/values.py
```

or a small dedicated runtime formatting function.

Do NOT put formatting logic inside AST.

---

# Required fallback formatting

If ARS 0.0.1 does not explicitly define display formatting, use:

```text
None        → "null"
False       → "false"
True        → "true"
int/float   → normal textual number
str         → contents without quotes
Duration    → original lexical text
Percentage  → original lexical text
```

Examples:

```ars
print(null)
```

→

```text
null
```

```ars
print(true, false)
```

→

```text
true false
```

```ars
print(3s, 92.5%)
```

→

```text
3s 92.5%
```

---

# RangeValue formatting

Support deterministic formatting of the already implemented RangeValue.

Without explicit step:

```text
RangeValue(1, 10, None)
```

formats as:

```text
1..10
```

With explicit step:

```text
RangeValue(1, 10, 2)
```

formats as:

```text
1..10 by 2
```

Format nested scalar components using the same ARS runtime formatting helper.

Do not expand a range into elements.

---

# Unknown runtime value formatting

Do not blindly expose unstable object memory addresses such as:

```text
<BuiltinFunction object at 0x...>
```

If print receives a runtime value for which user-facing formatting is not defined, raise a focused formatting/evaluation error rather than leaking Python repr internals.

Builtin functions themselves do not need to be printable in this milestone unless the specification says otherwise.

---

# String formatting

A String runtime value prints its contents directly:

```ars
print("hello")
```

outputs:

```text
hello
```

not:

```text
"hello"
```

The quotes are source syntax, not runtime string contents.

---

# Boolean formatting

Use lowercase ARS spellings:

```text
true
false
```

not Python:

```text
True
False
```

---

# Null formatting

Use:

```text
null
```

not:

```text
None
```

---

# BuiltinFunction return value

The `print` built-in returns:

```text
None
```

representing ARS null.

Therefore:

```ars
result: print("hello")
```

is syntactically and dynamically valid in this milestone and binds:

```text
result → null
```

No effect/type validator exists yet.

---

# Nested calls

The runtime callable mechanism should naturally support syntax such as:

```ars
print(print("inner"))
```

Evaluation order:

1. resolve outer print;
2. evaluate inner CallExpression;
3. inner print emits `inner` and returns null;
4. outer print formats null and emits `null`;
5. outer call returns null.

This is a useful integration test.

---

# Calling returned callable

Parser supports:

```ars
factory()()
```

but TASK 032 only has the print built-in.

Do not invent `factory`.

The generic CallExpression evaluator should nevertheless operate on the evaluated callee value rather than assuming the AST callee is always Identifier.

This keeps future user-defined functions possible.

---

# Built-in object must be runtime value

Example conceptual lookup:

```text
Identifier("print")
    ↓
BuiltinFunction("print")
```

CallExpression then recognizes the resulting runtime value as ARS-callable.

Do not have CallExpression inspect the identifier spelling itself.

---

# Built-in shadowing fallback

Under the fallback policy:

```ars
print: 10
print("hello")
```

the second statement resolves lexical binding `print → 10` and therefore raises NotCallableError.

Do not secretly bypass Scope because the identifier spelling is `print`.

If the specification makes built-in names reserved, follow that instead and report the difference.

---

# Built-in arguments are runtime values

`BuiltinFunction` receives evaluated runtime values.

It does NOT receive AST argument nodes.

Do not make individual built-ins recursively evaluate their own AST arguments.

Interpreter owns argument evaluation.

---

# No lazy built-in arguments

`print` is eager.

All its supplied positional arguments are evaluated in source order before invocation.

Short-circuit behavior remains specific to:

```text
and
or
??
```

not generic CallExpression.

---

# Call result

`Interpreter.evaluate(CallExpression)` returns whatever the runtime callable returns.

For print:

```text
None
```

Future runtime callables may return other ARS values.

Do not force every call to return null.

---

# Call errors

Add focused errors only as needed.

Likely:

```text
NotCallableError
RuntimeFormattingError
```

or equivalent.

Do not create a huge invocation exception hierarchy.

---

# Built-in internal failures

Do not wrap the entire invocation system in:

```python
except Exception:
```

Expected ARS-level call errors should use focused Interpreter/runtime errors.

Unexpected implementation bugs should remain visible during development.

---

# No WARN conversion

Call/evaluation errors in TASK 032 remain Python-side ARS interpreter/runtime exceptions.

Do NOT convert:

```text
NotCallableError
UndefinedNameError
```

into WARN yet.

---

# No user-defined functions

Do NOT implement:

```ars
func add(a, b):
```

or function runtime closures.

The runtime callable abstraction is being introduced specifically so later function values can integrate without rewriting CallExpression.

---

# No `return`

No function return-control signal in this task.

---

# No MemberExpression

Do NOT implement:

```text
object.member
```

runtime resolution.

Do not use Python:

```python
getattr(...)
```

for ARS members.

That requires explicit ARS runtime object semantics.

---

# No `target.ping()`

Even though this is an important future ARS use case:

```ars
target.ping()
```

must remain unsupported because MemberExpression is unsupported.

Do not add fake network behavior.

---

# No named/system flags

Parser has not implemented call flags such as:

```ars
scan(.timeout: 2s)
```

Do not introduce them at runtime.

---

# Tests

Add focused tests, preferably:

```text
tests/runtime/test_callables.py
tests/interpreter/test_call_evaluation.py
tests/interpreter/test_builtin_print.py
```

Follow current organization if a smaller number of files is cleaner.

---

# Runtime callable test

Verify BuiltinFunction or equivalent:

- has stable name;
- implements async invocation;
- receives an immutable ordered argument tuple;
- returns implementation result.

Do not test private implementation details unnecessarily.

---

# Simple call test

Using parsed source:

```ars
print("hello")
```

verify:

```text
output == ["hello"]
evaluation result is None
```

---

# Zero argument print

```ars
print()
```

must produce:

```text
[""]
```

under fallback semantics.

---

# Multi-argument print

```ars
print("value:", 10, true, null)
```

expected fallback output:

```text
value: 10 true null
```

---

# Runtime scalar formatting

Test:

```ars
print(10)
print(3.5)
print(true)
print(false)
print(null)
print("hello")
```

Verify ARS spellings, not Python repr spellings.

---

# Duration / percentage formatting

```ars
print(3s)
print(92.5%)
```

must preserve lexical text.

---

# Range formatting

```ars
print(1..10)
print(1..10 by 2)
```

must not expand the range.

Expected fallback output:

```text
1..10
1..10 by 2
```

---

# Expression arguments

```ars
print(1 + 2 * 3)
```

outputs:

```text
7
```

---

# Identifier argument

```ars
value: 10
print(value)
```

outputs `10`.

---

# Constant argument

```ars
#limit: 10
print(limit)
```

outputs `10`.

---

# Null coalescing argument

```ars
value: null
print(value ?? 42)
```

outputs `42`.

---

# Nested print

```ars
print(print("inner"))
```

must output, in order:

```text
inner
null
```

and final evaluation result is None.

---

# Evaluation order

Use custom callable/test values if necessary to prove call arguments evaluate sequentially in source order.

Do not use concurrency.

---

# Missing callee

```ars
missing()
```

must raise UndefinedNameError.

---

# Non-callable

```ars
value: 10
value()
```

must raise NotCallableError or equivalent.

No raw Python TypeError.

---

# Lexical shadowing fallback

If built-in shadowing is not overridden by the spec:

```ars
print: 10
print("hello")
```

must raise NotCallableError because lexical lookup wins.

---

# Explicit Scope built-in lookup

Verify existing lexical Scope lookup continues to take precedence before built-in lookup.

Do not alter parent-scope behavior.

---

# Call as assignment RHS

```ars
result: print("hello")
```

must:

```text
emit "hello"
bind result == None
```

---

# Multiple calls Program

```ars
print("one")
print("two")
print("three")
```

must produce output in exact source order.

---

# Unsupported member call

Critical regression:

```ars
target.ping()
```

must still fail because MemberExpression remains unsupported.

Do not fake target/member semantics.

---

# Unsupported IF regression

```ars
if true:
    print("yes")
```

must still raise UnsupportedNodeError for IfStatement when evaluation reaches it.

TASK 033 implements it.

---

# Empty Program regression

Still returns None and emits nothing.

---

# Existing TASK 031 regression

All existing:

```text
literal
identifier
scope
assignment
constant
arithmetic
comparison
logical
??
range
Program
```

tests remain green.

---

# Full vertical integration before IF

Use:

```ars
#target: 20

value: 10
result: value * 2

print("result:", result)
print("matches:", result = target)
```

Evaluate:

```text
Lexer
 ↓
Parser.parse_program()
 ↓
Interpreter.evaluate(program)
```

Expected fallback output:

```text
result: 20
matches: true
```

Final Program result is the return value of the final print call:

```text
None
```

---

# Full regression

Run:

```text
python -m pytest
```

All tests must pass.

---

# Explicitly out of scope

Do NOT implement:

- MemberExpression evaluation;
- attribute/member lookup;
- `getattr`;
- target/network runtime objects;
- user-defined functions;
- FunctionDeclaration;
- ReturnStatement;
- Block execution;
- IfStatement execution;
- loops;
- break/continue;
- collect;
- except;
- WARN;
- runtime networking;
- files;
- subprocess;
- HTTP;
- concurrent argument evaluation;
- named/system flags;
- keyword arguments.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. an ARS runtime callable boundary exists.
2. invocation is asynchronous.
3. CallExpression evaluates callee first.
4. arguments evaluate sequentially in source order.
5. only ARS runtime callable values can be invoked.
6. non-callables raise focused error.
7. built-in registry exists.
8. lexical names and built-ins resolve using the documented policy.
9. built-in print exists.
10. print uses an injectable output sink.
11. print zero/multiple arguments follow spec/fallback semantics.
12. ARS bool/null formatting is not Python formatting.
13. Duration/Percentage preserve their textual value.
14. RangeValue prints deterministically without expansion.
15. print returns ARS null.
16. call results may participate in existing assignments/expressions.
17. nested calls work.
18. MemberExpression remains unsupported.
19. IfStatement remains unsupported.
20. user-defined functions remain unsupported.
21. execution remains async and sequential.
22. no eval/exec/compile/transpilation exists.
23. full test suite passes.
24. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact runtime callable / CallExpression / built-in print functionality.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Callable model

Describe the ARS runtime callable abstraction and how CallExpression invokes it.

## Built-in lookup

State exact lexical-scope versus built-in lookup policy.

## Print

State:

- supported arity;
- output formatting;
- return value;
- output sink behavior.

## Evaluation order

Confirm callee then positional arguments are evaluated sequentially.

## Errors

List focused call/formatting errors.

## Unsupported runtime

Confirm:

```text
MemberExpression
IfStatement
Block
user functions
```

remain unsupported.

## Ambiguities

Report anything ARS 0.0.1 does or does not define about:

- built-in shadowing;
- print arity;
- print formatting;
- print return value;
- runtime callable representation.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
PARSER → AST ✅

INTERPRETER
├── core values/operators ✅
├── scope/assignments/constants ✅
├── Program ✅
├── runtime callable boundary ✅
├── CallExpression ✅
├── built-in print ✅
├── MemberExpression ❌
├── Block execution ❌
└── If execution ❌
```

## Next milestone

`Interpreter: Block and if / elif / else execution`

Do not implement it.
