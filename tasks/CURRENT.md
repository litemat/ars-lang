# TASK 031 — Interpreter: core expressions, Program, assignments and constants

## Goal

Implement the first real ARS evaluation semantics on top of the async Interpreter and lexical Scope foundation created in TASK 030.

This milestone evaluates:

- `Program`
- scalar literals
- identifiers
- unary expressions
- core arithmetic expressions
- equality/order comparisons
- logical `and` / `or`
- null coalescing `??`
- `RangeExpression` as a runtime range value
- `AssignmentStatement`
- `ConstantDeclaration`
- `ExpressionStatement`

This milestone does NOT evaluate:

- `CallExpression`
- `MemberExpression`
- `IfStatement`
- `Block`
- functions
- loops
- WARN
- network/runtime I/O

The entire evaluation path remains asynchronous and sequential.

---

# Required reading

Read before editing:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant evaluation/value/operator/assignment/constant sections of `docs/specs/ARS_0.0.1.md`
- `ars/ast.py`
- `ars/interpreter.py`
- `ars/runtime/scope.py`
- relevant exports from `ars/runtime/`
- TASK 030 runtime/interpreter tests
- current AST operator definitions

Do not read later specs for feature implementation.

Current target:

```text
ARS 0.0.1
```

The authoritative 0.0.1 specification wins where it explicitly defines runtime semantics.

For semantics not explicitly defined there, use the fallback rules stated in this task.

---

# Architecture

Preserve:

```text
ARS AST
   ↓
async Interpreter.evaluate(...)
   ↓
Scope / runtime values
```

Do NOT:

- execute source strings;
- run Lexer/Parser inside Interpreter;
- transpile to Python;
- use `eval`;
- use `exec`;
- use `compile`;
- add `evaluate()` methods to AST nodes.

AST remains passive.

---

# Async requirement

All recursive evaluation continues through:

```python
await self.evaluate(...)
```

or an equivalent async private dispatch path.

Do not introduce a parallel synchronous evaluator.

Execution in this milestone is sequential.

Do NOT use:

```text
asyncio.gather
TaskGroup
Semaphore
```

yet.

---

# Runtime scalar representation

Use native Python values for the simple scalar subset:

```text
ARS number  → int | float
ARS string  → str
ARS bool    → bool
ARS null    → None
```

`None` represents ARS null for this runtime stage.

This does NOT mean undefined names return None.

Undefined names still raise the focused Scope error from TASK 030.

---

# Duration and percentage runtime values

Do not collapse these into ordinary strings.

Add small immutable ARS-owned runtime value records, preferably in:

```text
ars/runtime/values.py
```

Conceptually:

```python
DurationValue(text: str)
PercentageValue(text: str)
```

Preserve their lexer/AST lexical representation for now.

Examples:

```ars
3s
250ms
92.5%
```

become distinct runtime values rather than Python strings.

Do NOT yet implement:

- duration conversion;
- unit normalization;
- percentage arithmetic;
- implicit conversion to seconds;
- implicit conversion to 0.925.

Those semantics can be added deliberately later.

---

# Runtime RangeValue

Add an immutable ARS-owned runtime representation:

```python
RangeValue(
    start: object,
    end: object,
    step: object | None,
)
```

`RangeValue` represents an ARS inclusive range.

Do NOT use Python `range` as the stored runtime representation.

Python range is half-open and integer-specific, while ARS ranges are language-owned and inclusive.

TASK 031 does NOT expand the range into a list.

Example:

```ars
1..10
```

evaluates to conceptually:

```text
RangeValue(
    start=1,
    end=10,
    step=None,
)
```

Example:

```ars
1..10 by 2
```

evaluates to:

```text
RangeValue(
    start=1,
    end=10,
    step=2,
)
```

Do not synthesize step `1` when AST step is None.

---

# Program evaluation

Implement evaluation of:

```text
Program
```

sequentially in source order.

Conceptually:

```text
result = None

for statement in program.statements:
    result = await evaluate(statement, scope)

return result
```

Empty Program returns:

```text
None
```

Program evaluation uses the supplied Scope, or Interpreter.global_scope when none is supplied.

Do NOT automatically create a child Scope for Program.

---

# Sequential execution

This source:

```ars
a: 1
b: a + 1
c: b + 1
```

must evaluate in source order so later statements observe earlier bindings.

Do not parallelize Program statements.

---

# Literal evaluation

Implement:

```text
NumberLiteral
StringLiteral
BooleanLiteral
NullLiteral
DurationLiteral
PercentageLiteral
```

Mappings:

```text
NumberLiteral     → its existing int/float value
StringLiteral     → its decoded str value
BooleanLiteral    → bool
NullLiteral       → None
DurationLiteral   → DurationValue
PercentageLiteral → PercentageValue
```

Do not reinterpret source text already decoded by Lexer/Parser.

---

# Identifier evaluation

Implement:

```text
Identifier(name)
    ↓
scope.get(name)
```

Use the lexical Scope mechanism from TASK 030.

Do not access internal binding dictionaries directly.

Unknown identifier must propagate the focused:

```text
UndefinedNameError
```

or equivalent established TASK 030 exception.

Do not convert undefined names to null.

---

# AssignmentStatement semantics

ARS syntax:

```ars
name: expression
```

is the language's ordinary binding/assignment construct.

If ARS 0.0.1 explicitly defines declaration/reassignment behavior, follow it.

Otherwise TASK 031 authorizes this fallback:

1. evaluate RHS;
2. if the name already resolves in the lexical chain, rebind the nearest existing mutable binding;
3. if the name does not resolve, define a new mutable binding in the current Scope;
4. if the nearest existing binding is constant, propagate `ConstantReassignmentError`.

Conceptually:

```text
name exists → rebind
name absent → define current
```

Do not create a new Scope.

---

# Assignment return value

An evaluated AssignmentStatement returns the value assigned.

Example:

```ars
value: 10
```

returns runtime value:

```text
10
```

This makes sequential evaluation deterministic and useful to embedders without changing statement syntax.

If the authoritative 0.0.1 spec explicitly specifies another result, follow the spec and report it.

---

# ConstantDeclaration semantics

For:

```ars
#limit: expression
```

1. evaluate RHS;
2. define a new local binding using:

```text
constant=True
```

3. return the resulting value.

Use the Scope definition mechanism from TASK 030.

A duplicate LOCAL declaration must therefore raise the established duplicate-binding error.

Do not silently replace an existing local binding.

---

# Constant versus assignment

Example:

```ars
#limit: 10
limit: 20
```

must fail during execution because ordinary assignment attempts to rebind an existing constant.

Do not convert this into WARN yet.

Propagate the focused constant reassignment runtime error.

---

# Constant references

Given:

```ars
#limit: 10
value: limit
```

the Identifier `limit` resolves through ordinary Scope lookup.

There is no ConstantReference runtime node.

---

# ExpressionStatement

Evaluate its contained expression and return that value.

Example:

```ars
1 + 2
```

ExpressionStatement result:

```text
3
```

No side-effect validation is performed yet.

---

# Unary operators

Implement existing:

```text
UnaryOperator.PLUS
UnaryOperator.MINUS
UnaryOperator.NOT
```

---

# Numeric definition

For arithmetic unary/binary operators, treat:

```text
int
float
```

as numbers, but do NOT accidentally treat Python:

```text
bool
```

as a number merely because `bool` subclasses `int`.

Use an explicit numeric check that excludes bool.

---

# Unary PLUS

```ars
+10
```

→ `10`

```ars
+3.5
```

→ `3.5`

Reject unsupported operand types with a focused Interpreter evaluation/operand error.

Do not let raw Python TypeError escape.

---

# Unary MINUS

```ars
-10
```

→ `-10`

Same numeric restrictions.

---

# Unary NOT

If the ARS 0.0.1 spec defines truthiness, follow it.

Otherwise TASK 031 uses strict boolean NOT:

```text
not true  → false
not false → true
```

Non-boolean operands raise a focused operand/type error.

Do not silently adopt Python truthiness for arbitrary objects unless the ARS spec says so.

---

# Arithmetic binary operators

Implement:

```text
ADD
SUBTRACT
MULTIPLY
DIVIDE
MODULO
```

for numeric operands.

Required examples:

```ars
1 + 2       → 3
10 - 3      → 7
2 * 5       → 10
10 / 2      → 5.0
10 % 3      → 1
```

Preserve normal Python numeric int/float behavior where it matches these ARS semantics.

Do not implement speculative string concatenation unless ARS 0.0.1 explicitly defines it.

---

# Invalid arithmetic operands

Parser accepts syntax such as:

```ars
"hello" - true
```

but Interpreter must reject unsupported runtime operands with a focused ARS interpreter error.

Do not leak raw:

```text
TypeError
AttributeError
```

from Python operations.

---

# Division/modulo by zero

Do not leak Python:

```text
ZeroDivisionError
```

directly.

Translate it to a focused Interpreter evaluation error.

Do NOT convert it to WARN in TASK 031.

WARN value semantics come later.

---

# Equality

Implement:

```text
EQUAL
NOT_EQUAL
```

for evaluated runtime values.

Examples:

```ars
10 = 10       → true
10 != 20      → true
null = null   → true
false = false → true
```

Do not confuse equality with assignment.

---

# Ordering comparisons

Implement:

```text
LESS
LESS_EQUAL
GREATER
GREATER_EQUAL
```

according to explicit ARS 0.0.1 operand rules.

If the spec does not broaden ordering beyond numbers, use numeric operands only.

Do not let incompatible Python comparisons leak TypeError.

Examples required for numeric values:

```ars
1 < 2
1 <= 1
2 > 1
2 >= 2
```

---

# `is` and `in`

Read their runtime semantics in ARS 0.0.1 carefully.

If the specification defines them unambiguously, implement exactly those semantics.

If it does NOT define sufficient runtime semantics yet:

- do not substitute Python `is`;
- do not substitute arbitrary Python `in`;
- raise the Interpreter's explicit unsupported-operator error for those operators;
- report the ambiguity in completion.

In particular, do NOT use Python object identity for arbitrary ARS scalar values merely because the operator is spelled `is`.

---

# Logical AND / OR

Implement short-circuit evaluation.

Do NOT eagerly evaluate both operands before dispatching BinaryExpression.

---

# AND

If left evaluates to false:

```ars
false and missing_name
```

must return false without evaluating `missing_name`.

If left is true, evaluate the right side.

Follow ARS 0.0.1 truthiness rules.

If unspecified, require boolean operands.

---

# OR

If left evaluates to true:

```ars
true or missing_name
```

must return true without evaluating `missing_name`.

If left is false, evaluate the right side.

Again use ARS truthiness if specified, otherwise strict bool.

---

# Why AND/OR need special dispatch

Do NOT implement AND/OR by first doing:

```python
left = await evaluate(...)
right = await evaluate(...)
```

because that destroys short-circuit behavior.

Handle them before ordinary eager binary evaluation.

---

# Null coalescing

Implement:

```ars
left ?? right
```

with null-only lazy fallback.

Algorithm:

```text
left_value = evaluate(left)

if left_value is not null:
    return left_value

return evaluate(right)
```

With current null representation:

```text
null == None
```

for this check.

---

# `??` is NOT truthiness

These must NOT fall back:

```ars
false ?? true
0 ?? 10
"" ?? "fallback"
```

Only ARS null triggers RHS evaluation.

---

# Null-coalescing short circuit

Example:

```ars
10 ?? missing_name
```

must return 10 without evaluating `missing_name`.

But:

```ars
null ?? missing_name
```

must evaluate RHS and therefore raise UndefinedNameError.

This should be explicitly tested.

---

# RangeExpression evaluation

Evaluate:

```text
start
end
optional step
```

sequentially and create `RangeValue`.

Example:

```ars
1 + 1..10 by 2
```

produces a RangeValue containing evaluated runtime values.

Do not iterate it.

Do not validate zero step yet unless ARS 0.0.1 explicitly requires validation at construction time.

Do not convert to Python range/list.

---

# Range inclusivity

RangeValue represents an inclusive ARS range by type semantics.

Do not add Python half-open behavior.

Actual iteration/membership behavior may be implemented in a later runtime task.

---

# Calls remain unsupported

This must still raise UnsupportedNodeError:

```ars
print("hello")
```

because CallExpression execution belongs to TASK 032.

Do not add built-ins yet.

---

# Member access remains unsupported

This remains unevaluated:

```ars
response.code
```

Do not use Python `getattr()` yet.

ARS runtime/member resolution will be designed separately.

---

# IF remains unsupported

Even though IfStatement parses, calling Interpreter on it in TASK 031 must still raise UnsupportedNodeError.

TASK 033 owns conditional execution.

---

# Block remains unsupported directly

Do not implement standalone Block evaluation in TASK 031 merely for IF.

TASK 033 will decide block execution/scope behavior together with conditionals.

---

# Program containing unsupported statement

If Program reaches an unsupported node such as CallExpression wrapped in ExpressionStatement, evaluation fails at that point.

Do not skip unsupported statements.

Do not continue after failure.

---

# Errors

Keep the error hierarchy small.

Existing:

```text
InterpreterError
UnsupportedNodeError
```

may be extended with focused types conceptually like:

```text
EvaluationError
├── InvalidOperandError
├── DivisionByZeroError
└── UnsupportedOperatorError
```

Exact naming may follow project conventions.

Do not build a large speculative error framework.

---

# Python exception boundary

For operations implemented in this task, avoid leaking incidental Python exceptions.

Translate expected language-operation failures into focused Interpreter errors.

Do NOT catch:

```python
except Exception:
```

around the entire evaluator.

Unexpected implementation bugs should still be visible during development.

---

# WARN boundary

Do NOT turn:

```text
UndefinedNameError
ConstantReassignmentError
InvalidOperandError
DivisionByZeroError
```

into ARS WARN values yet.

WARN semantics remain a later explicit milestone.

---

# Evaluation dispatch

Extend TASK 030's explicit, readable dispatch.

Supported production nodes after TASK 031:

```text
Program

NumberLiteral
StringLiteral
BooleanLiteral
NullLiteral
DurationLiteral
PercentageLiteral
Identifier

UnaryExpression
BinaryExpression
NullCoalesceExpression
RangeExpression

AssignmentStatement
ConstantDeclaration
ExpressionStatement
```

Unsupported:

```text
MemberExpression
CallExpression
Block
IfStatement
```

plus all future nodes.

Do not introduce reflection-heavy visitor infrastructure.

---

# Evaluation scope propagation

Every recursive child evaluation must use the active Scope.

Do not accidentally fall back to global_scope midway through a nested evaluation.

For example:

```text
evaluate AssignmentStatement in supplied child scope
    ↓
evaluate RHS in same supplied child scope
```

---

# Tests

Add focused tests, preferably:

```text
tests/runtime/test_values.py
tests/interpreter/test_core_evaluation.py
```

Keep TASK 030 tests.

---

# Required literal tests

Verify:

```text
10
3.5
"hello"
true
false
null
3s
92.5%
```

evaluate into their intended runtime representations.

---

# Identifier tests

- local lookup;
- parent lookup through an explicitly supplied child Scope;
- undefined identifier error.

---

# Assignment tests

Test:

```ars
value: 10
```

creates a mutable binding when absent.

Then:

```ars
value: 20
```

rebinds according to the selected ARS/fallback semantics.

Verify final lookup.

---

# Constant tests

```ars
#limit: 10
```

creates a constant binding.

Verify:

```text
value == 10
constant == true
```

through Scope APIs.

Then:

```ars
limit: 20
```

must fail constant rebind.

Duplicate local:

```ars
#limit: 10
#limit: 20
```

must fail according to Scope duplicate-definition behavior.

---

# Program sequential test

Use real Lexer + Parser:

```ars
a: 1
b: a + 1
c: b + 1
```

After evaluation:

```text
a == 1
b == 2
c == 3
```

---

# Arithmetic tests

Cover:

```text
+ - * / %
```

and mixed precedence through a parsed source expression:

```ars
result: 1 + 2 * 3
```

→ `7`

---

# Unary tests

Cover:

```ars
-10
+10
not true
not false
```

and invalid operands.

---

# Comparison tests

Cover numeric:

```text
=
!=
<
<=
>
>=
```

including arithmetic operands.

---

# Logical short-circuit tests

Critical:

```ars
false and missing_name
```

must not resolve missing_name.

```ars
true or missing_name
```

must not resolve missing_name.

Also test the paths where RHS is required.

---

# Null coalescing tests

Critical:

```ars
false ?? true
```

returns false.

```ars
0 ?? 10
```

returns 0.

```ars
null ?? 10
```

returns 10.

```ars
10 ?? missing_name
```

returns 10 without undefined-name error.

```ars
null ?? missing_name
```

raises UndefinedNameError.

---

# Range tests

Verify:

```ars
1..10
```

returns RangeValue with:

```text
start=1
end=10
step=None
```

and:

```ars
1..10 by 2
```

has step 2.

No list expansion.

---

# Duration/percentage tests

Verify they are NOT plain strings.

Verify exact lexical payload is retained.

---

# ExpressionStatement result

Example:

```ars
1 + 2
```

evaluates to `3`.

---

# Program result

Empty Program returns None.

For non-empty Program, verify the selected sequential-result behavior from this task/spec.

---

# Unsupported node regression

These must still fail explicitly:

```ars
print("hello")
```

and:

```ars
if true:
    value: 1
```

with UnsupportedNodeError at the appropriate unimplemented AST node.

Do not accidentally implement TASK 032/033.

---

# Full source integration

Use:

```ars
#limit: 10

value: 5
result: value * 2
healthy: result = limit
selected: null ?? 42
ports: 1..10 by 2

result = limit
```

Run:

```text
Lexer
 ↓
Parser.parse_program()
 ↓
Interpreter.evaluate(program)
```

Verify:

```text
limit    == 10 and constant
value    == 5
result   == 10
healthy  == true
selected == 42
ports    == RangeValue(1, 10, 2)
```

and final equality expression evaluates true.

---

# No parser changes unless absolutely required

TASK 031 is an Interpreter/runtime task.

Do not refactor parser grammar.

Existing parser suite must remain green.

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

- CallExpression execution;
- built-ins;
- print;
- MemberExpression evaluation;
- Python getattr bridging;
- Block execution;
- IfStatement execution;
- function declarations;
- return;
- for;
- loop;
- break;
- continue;
- collect;
- except;
- WARN;
- network calls;
- file I/O;
- subprocesses;
- HTTP;
- concurrency.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. Program executes sequentially.
2. all scalar literal types have runtime values.
3. Identifier resolves through Scope.
4. assignments create/rebind according to the specified policy.
5. constants are defined with constant metadata.
6. constant reassignment fails.
7. ExpressionStatement evaluates its expression.
8. unary numeric and NOT semantics work.
9. arithmetic operators work for supported numeric values.
10. numeric comparisons/equality work.
11. AND/OR short-circuit.
12. `??` is null-only and short-circuiting.
13. RangeExpression creates ARS RangeValue without expansion.
14. Duration/Percentage stay distinct from strings.
15. expected operand/runtime failures use focused Interpreter errors.
16. no WARN conversion exists.
17. CallExpression remains unsupported.
18. MemberExpression remains unsupported.
19. IfStatement/Block execution remain unsupported.
20. evaluation remains async and sequential.
21. no eval/exec/compile/transpilation exists.
22. full test suite passes.
23. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact evaluation semantics added.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Runtime values

Describe scalar, DurationValue, PercentageValue and RangeValue representations.

## Assignment semantics

State exactly how `name: value` behaves when:

- name is absent;
- mutable name already exists;
- constant name already exists;
- parent binding exists.

## Constants

Confirm ConstantDeclaration uses Scope constant metadata.

## Short circuiting

Confirm AND / OR / `??` lazy behavior.

## Errors

List focused evaluation errors added and confirm expected Python operation exceptions do not leak.

## Unsupported nodes

Confirm CallExpression, MemberExpression, IfStatement and Block remain unsupported.

## Ambiguities

Report what ARS 0.0.1 says or does not say about:

- truthiness;
- `is`;
- `in`;
- ordering non-numeric values;
- assignment scope/rebinding;
- Program result value.

Do not invent missing semantics beyond the explicit fallback rules in this task.

## Current pipeline

```text
SOURCE → LEXER → TOKENS ✅
PARSER → AST ✅

INTERPRETER
├── Scope / bindings ✅
├── Program ✅
├── literals / identifiers ✅
├── unary / arithmetic ✅
├── comparisons ✅
├── logical short circuit ✅
├── ?? ✅
├── ranges as values ✅
├── assignments ✅
├── constants ✅
├── calls ❌
├── member runtime ❌
└── if execution ❌
```

## Next milestone

`Interpreter: CallExpression and built-in print`

Do not implement it.
