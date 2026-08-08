# TASK 033 — Interpreter: Block and if / elif / else execution

## Goal

Implement execution of:

```text
Block
IfStatement
ElifClause
```

for ARS 0.0.1.

After this milestone, the first complete executable ARS vertical slice must work:

```ars
#target: 20

value: 10
result: value * 2

if result = target:
    print("works")
else:
    print("failed")
```

Expected output:

```text
works
```

This milestone adds:

- sequential Block evaluation;
- IF condition evaluation;
- ordered ELIF evaluation;
- optional ELSE execution;
- branch short-circuiting;
- branch result propagation;
- explicit condition-type validation;
- integration with existing Scope, Program, calls and built-in print.

Do NOT implement:

- MemberExpression runtime semantics;
- user-defined functions;
- loops;
- return;
- WARN;
- except;
- when;
- concurrency;
- networking.

---

# Required reading

Before editing code, read:

- `AGENTS.md`
- `docs/CURRENT.md`
- `tasks/CURRENT.md`
- relevant condition / block / scope / truthiness sections of `docs/specs/ARS_0.0.1.md`
- `ars/ast.py`
- `ars/interpreter.py`
- `ars/runtime/scope.py`
- `ars/runtime/values.py`
- `ars/runtime/callables.py` or equivalent
- TASK 030–032 interpreter/runtime tests
- parser IF/Block tests

Current target remains:

```text
ARS 0.0.1
```

If ARS 0.0.1 explicitly defines:

- truthiness;
- branch scope creation;
- Block return value;
- IfStatement result value;

follow the authoritative specification.

Otherwise use the fallback semantics defined below and report that fallback in completion.

---

# Existing runtime support

Currently implemented:

```text
Interpreter
├── async evaluate ✅
├── Scope / bindings ✅
├── Program ✅
├── literals ✅
├── Identifier ✅
├── unary / arithmetic ✅
├── comparisons ✅
├── logical short circuit ✅
├── ?? ✅
├── RangeValue ✅
├── assignments ✅
├── constants ✅
├── ExpressionStatement ✅
├── CallExpression ✅
├── runtime callable boundary ✅
└── built-in print ✅
```

Still unsupported before TASK 033:

```text
Block
IfStatement
MemberExpression
```

TASK 033 implements the first two only.

---

# Async execution remains mandatory

All execution continues through the async Interpreter path.

Recursive execution uses:

```python
await self.evaluate(...)
```

or an equivalent async private dispatch method.

Do NOT introduce a synchronous Block/IF evaluator.

Do NOT call:

```python
asyncio.run(...)
```

inside Interpreter.

---

# Block evaluation

Implement evaluation for:

```text
Block
```

A Block executes its statements sequentially in exact source order.

Conceptually:

```text
result = None

for statement in block.statements:
    result = await evaluate(statement, scope)

return result
```

Although Parser currently requires at least one Statement in a source Block, the evaluator should remain robust if handed a manually constructed empty Block:

```text
Block(statements=())
```

Fallback result:

```text
None
```

Do not crash.

---

# Block evaluation scope

IMPORTANT:

`Block` itself is structural syntax.

Do NOT automatically create a child Scope merely because a Block is evaluated.

Instead:

```text
evaluate Block(block, scope)
```

executes using the Scope supplied by its owning construct.

This keeps scope creation policy with semantic owners such as future:

```text
functions
loops
other resource constructs
```

rather than hard-coding scope creation into Block itself.

---

# IF branch scope fallback

If the authoritative ARS 0.0.1 specification explicitly defines IF branch scope, follow it.

Otherwise TASK 033 fallback is:

```text
IF / ELIF / ELSE execute in the SAME active Scope
```

No automatic child Scope is created for conditional branches.

Example:

```ars
if true:
    value: 10

print(value)
```

under fallback semantics must allow `print(value)` to resolve `value`.

This is intentional.

Do not create branch-local Scope unless the authoritative specification requires it.

---

# Why Block itself should not create Scope

The same Block AST will later be reused by:

```text
IF
FUNC
FOR
LOOP
EXCEPT
```

These constructs may not all have identical scope semantics.

Therefore:

```text
Block = sequential statement container
```

not:

```text
Block = unconditional new lexical scope
```

Keep those concepts separate.

---

# IfStatement evaluation

Implement:

```text
IfStatement
├── condition
├── then_block
├── elif_clauses
└── else_block
```

Evaluation algorithm:

1. evaluate IF condition;
2. validate condition according to ARS truthiness rules;
3. if true:
   - evaluate then_block;
   - return its result;
   - do NOT evaluate ELIF or ELSE;

4. otherwise evaluate ELIF conditions in order;
5. execute the FIRST true ELIF body;
6. do not evaluate later branches;
7. if no IF/ELIF branch matches and ELSE exists, evaluate ELSE;
8. if no branch executes, return None.

---

# Condition evaluation

Reuse the condition/truthiness semantics established in TASK 031.

Do NOT create a second incompatible truthiness policy only for IF.

If TASK 031 established strict booleans because ARS 0.0.1 did not define broader truthiness, IF uses the same rule:

```text
true  → branch taken
false → branch skipped
```

Non-boolean condition values raise the same focused boolean/operand evaluation error family.

Do NOT use Python:

```python
if value:
```

on arbitrary ARS runtime values.

Python truthiness is not automatically ARS truthiness.

---

# Strict-boolean fallback

If the specification remains silent, these are valid:

```ars
if true:
    ...
```

```ars
if false:
    ...
```

```ars
if value = 10:
    ...
```

because equality evaluates to bool.

These should fail condition validation under strict fallback:

```ars
if 1:
    ...
```

```ars
if "hello":
    ...
```

```ars
if null:
    ...
```

```ars
if 1..10:
    ...
```

Do not silently coerce them.

---

# Reuse boolean validation

If TASK 031 already has a helper for:

```text
not
and
or
```

boolean validation, reuse or minimally generalize it.

Do not duplicate several slightly different:

```text
_is_truthy
_require_bool
_validate_condition
```

implementations.

Keep one coherent ARS condition rule.

---

# IF condition is evaluated once

Example:

```ars
if expression:
```

evaluate `expression` exactly once.

Do not reevaluate it during branch selection.

This will matter later when expressions may perform I/O or calls.

---

# ELIF evaluation

ELIF clauses are evaluated strictly in source order.

Example:

```ars
if first:
    ...
elif second:
    ...
elif third:
    ...
```

If IF is false:

1. evaluate `second`;
2. if true, execute its body;
3. do NOT evaluate `third`.

If second is false:

1. evaluate third;
2. execute it only if true.

---

# ELIF short circuit

Critical:

```ars
if true:
    print("if")
elif missing_name:
    print("elif")
```

must succeed and output only:

```text
if
```

`missing_name` must never be resolved.

---

# Later ELIF short circuit

Example:

```ars
if false:
    print("if")
elif true:
    print("first")
elif missing_name:
    print("second")
```

must output:

```text
first
```

and never evaluate the final ELIF condition.

---

# ELSE execution

ELSE has no condition.

Execute it only when:

```text
IF condition false
AND every ELIF condition false
```

If there is no ELSE and nothing matched:

```text
IfStatement result = None
```

---

# Branch body execution

A selected branch body uses normal:

```text
Block evaluation
```

Do not manually duplicate statement loops inside IfStatement.

Conceptually:

```python
return await self.evaluate(selected_block, scope)
```

Reuse Block dispatch.

---

# Branch result

Fallback:

```text
IfStatement result = result returned by executed Block
```

Examples:

```ars
if true:
    10
```

returns:

```text
10
```

because the Block's final ExpressionStatement returns 10.

Example:

```ars
if false:
    10
```

with no ELSE returns:

```text
None
```

If the authoritative specification defines statement results differently, follow it and report the difference.

---

# Block result

Fallback Block result:

```text
result of final executed Statement
```

Example:

```text
Block
├── AssignmentStatement → 10
├── AssignmentStatement → 20
└── ExpressionStatement → 30
```

Block returns:

```text
30
```

No extra wrapper is required.

---

# Assignment inside IF

With same-scope fallback:

```ars
value: 1

if true:
    value: 2
```

must leave:

```text
value == 2
```

after execution.

This uses the existing assignment rebind semantics from TASK 031.

Do not special-case assignment inside IF.

---

# New binding inside IF

Fallback:

```ars
if true:
    created: 42

print(created)
```

must work because the branch uses the same active Scope.

If authoritative spec says IF creates scope, follow the spec instead and report the difference.

---

# Constant inside IF

Syntactically/runtime mechanically:

```ars
if true:
    #limit: 10

print(limit)
```

under same-scope fallback defines `limit` in the active Scope.

Existing constant rules still apply.

Do not create separate constant behavior for conditional branches.

---

# Constant reassignment in branch

Example:

```ars
#limit: 10

if true:
    limit: 20
```

must propagate the existing:

```text
ConstantReassignmentError
```

Do not convert it to false branch behavior.

Do not catch it.

---

# Calls inside branches

TASK 032 already supports CallExpression.

Therefore:

```ars
if true:
    print("yes")
```

must now execute normally.

No special print logic belongs inside IfStatement.

---

# Calls in conditions

Calls are valid expressions.

Therefore syntactically/runtime:

```ars
if some_callable():
    ...
```

may work if that callable exists and returns a valid condition value.

For the current built-in set:

```ars
if print("x"):
```

print returns null, so under strict boolean fallback the condition must fail type validation AFTER outputting `x`.

Do not prohibit CallExpression conditions in Parser/Interpreter merely because print is the only current built-in.

---

# Condition errors propagate

Example:

```ars
if missing_name:
    print("x")
```

must propagate UndefinedNameError.

Do not treat condition errors as false.

---

# Branch errors propagate

Example:

```ars
if true:
    missing_name
else:
    print("fallback")
```

must fail while executing the IF body.

Do NOT then execute ELSE as error recovery.

`else` handles false conditions, not runtime failure.

---

# No WARN behavior yet

Future ARS WARN semantics may affect resilient control flow.

TASK 033 does NOT implement them.

A runtime/interpreter error is not automatically:

```text
false
null
WARN
```

and does not cause ELSE.

---

# Program execution integration

Program sequential execution already exists.

Now this source:

```ars
value: 1

if true:
    value: 2

result: value
```

must execute in order and leave:

```text
value == 2
result == 2
```

under fallback same-scope semantics.

---

# IF followed by statement

Parser already supports:

```ars
if ready:
    value: 1
next: 2
```

Interpreter must execute both Program statements in source order.

No additional structural behavior is required from Interpreter.

---

# Nested IF

Nested IfStatement evaluation should work naturally because:

```text
Block evaluation
    ↓
evaluate nested Statement
    ↓
IfStatement evaluation
```

Example:

```ars
if true:
    if true:
        print("nested")
```

must output:

```text
nested
```

---

# Nested ELSE

Parser has already resolved branch ownership structurally.

Interpreter must simply execute the AST it receives.

Do NOT perform source-level dangling-else logic.

---

# Nested branch short circuit

Example:

```ars
if true:
    if false:
        print("wrong")
    else:
        print("right")
```

outputs:

```text
right
```

---

# IF / ELIF / ELSE complete example

```ars
code: 500

if code = 200:
    print("healthy")
elif code >= 500:
    print("critical")
else:
    print("unknown")
```

must output:

```text
critical
```

---

# First vertical slice

Critical integration source:

```ars
#target: 20

value: 10
result: value * 2

if result = target:
    print("works")
else:
    print("failed")
```

Expected:

```text
works
```

Final Scope:

```text
target → 20 constant
value  → 10 mutable
result → 20 mutable
```

No `failed` output.

---

# False branch integration

Same program with:

```ars
#target: 30
```

must output:

```text
failed
```

---

# ELIF integration

```ars
#healthy: 200
#critical: 500

code: 503

if code = healthy:
    print("healthy")
elif code >= critical:
    print("critical")
else:
    print("unknown")
```

Expected:

```text
critical
```

---

# Condition side effects / evaluation order

Use calls/output to verify a branch condition executes only when reached.

For example, a custom test runtime callable may return bool while recording invocation order.

Do not introduce production-only test built-ins if test injection can handle this cleanly.

---

# No concurrent branch evaluation

Never evaluate:

```text
IF
ELIF
ELIF
```

conditions concurrently.

Branch selection is strictly sequential.

No:

```text
asyncio.gather
TaskGroup
```

---

# No speculative branch execution

Do not evaluate the bodies of unselected branches.

This is essential because future bodies may perform:

```text
network calls
process execution
file changes
```

---

# Direct Block evaluation

`await interpreter.evaluate(block, scope)` should now execute the Block because Block has actual semantics in this milestone.

This is useful for future compound constructs.

It does NOT create a Scope automatically.

---

# Unsupported MemberExpression remains unchanged

This source:

```ars
target.ping()
```

still reaches:

```text
CallExpression
    ↓ evaluate callee
MemberExpression
    ↓
UnsupportedNodeError
```

TASK 033 must not implement member resolution.

---

# No Python getattr

Do not add:

```python
getattr(...)
```

as ARS member behavior.

Member runtime semantics are a future explicit milestone.

---

# No functions

Do not implement:

```ars
func test():
```

or closures/parameters/ReturnStatement.

The callable boundary from TASK 032 is merely infrastructure for future functions.

---

# No loop control

Do not implement:

```text
FOR
LOOP
BREAK
CONTINUE
COLLECT
```

---

# No scope redesign

TASK 030 already supplied lexical Scope mechanics.

TASK 033 should not redesign Scope.

Only use existing APIs:

```text
get
define
rebind
child
...
```

as needed.

If IF uses same-scope fallback, no child Scope call is needed.

---

# No parser modifications expected

Parser already supports:

```text
Block
IfStatement
ElifClause
```

TASK 033 is an Interpreter task.

Do not change grammar unless a concrete existing bug prevents valid parsed AST from being executed.

If such a bug is discovered, report it before making any broader parser refactor.

---

# Focused errors

No large new error hierarchy should be necessary.

Condition type failure should preferably reuse the existing invalid operand/type error infrastructure from TASK 031.

If a small dedicated error such as:

```text
InvalidConditionError
```

is materially clearer and matches existing design, it is acceptable.

Do not add multiple overlapping condition error types.

---

# Tests

Add focused tests, preferably:

```text
tests/interpreter/test_block_evaluation.py
tests/interpreter/test_if_evaluation.py
tests/interpreter/test_first_vertical.py
```

or equivalent current structure.

---

# Block test — empty manual Block

Manually constructed:

```text
Block(statements=())
```

returns None.

---

# Block test — one statement

Block containing one ExpressionStatement returns that statement result.

---

# Block test — sequential execution

Block:

```ars
a: 1
b: a + 1
b
```

must return 2 and preserve Scope changes.

---

# Block test — same Scope

Verify direct Block evaluation uses supplied Scope rather than automatically creating child Scope.

---

# IF true

```ars
if true:
    print("yes")
```

outputs:

```text
yes
```

---

# IF false without ELSE

```ars
if false:
    print("no")
```

outputs nothing and returns None.

---

# IF false with ELSE

```ars
if false:
    print("wrong")
else:
    print("right")
```

outputs only:

```text
right
```

---

# IF true skips ELSE

```ars
if true:
    print("right")
else:
    missing_name
```

must succeed.

ELSE must not be evaluated.

---

# IF true skips ELIF conditions

```ars
if true:
    print("right")
elif missing_name:
    print("wrong")
```

must succeed.

---

# First ELIF selected

```ars
if false:
    print("if")
elif true:
    print("elif")
else:
    print("else")
```

outputs only:

```text
elif
```

---

# ELIF ordering

Test several ELIF clauses.

Only first true clause executes.

Later conditions are not evaluated.

---

# ELSE only after all false

Verify:

```ars
if false:
    ...
elif false:
    ...
elif false:
    ...
else:
    print("else")
```

---

# Invalid condition type

Under strict boolean fallback:

```ars
if 1:
    print("x")
```

must raise the focused condition/operand error.

No Python truthiness.

---

# Comparison condition

```ars
value: 10

if value = 10:
    print("yes")
```

must work.

---

# Logical condition

```ars
ready: true
connected: true

if ready and connected:
    print("yes")
```

must work.

---

# Assignment mutation inside branch

```ars
value: 1

if true:
    value: 2

print(value)
```

expected fallback output:

```text
2
```

---

# New binding inside branch

Fallback:

```ars
if true:
    value: 42

print(value)
```

outputs:

```text
42
```

unless authoritative scope semantics explicitly differ.

---

# Constant inside branch

Test according to chosen authoritative/fallback scope semantics.

---

# Constant rebind propagation

```ars
#limit: 10

if true:
    limit: 20
```

must fail with existing constant reassignment error.

---

# Nested IF

```ars
if true:
    if true:
        print("nested")
```

outputs:

```text
nested
```

---

# Nested inner ELSE

```ars
if true:
    if false:
        print("wrong")
    else:
        print("right")
```

outputs `right`.

---

# Outer ELSE

Use existing parsed structure and verify Interpreter obeys it without dangling-else heuristics.

---

# Branch result test

Fallback:

```ars
if true:
    42
```

returns 42.

```ars
if false:
    42
```

returns None.

---

# Program continues after IF

```ars
if true:
    print("if")

print("after")
```

outputs:

```text
if
after
```

---

# Member runtime still unsupported

Verify:

```ars
if true:
    target.ping()
```

still fails with UnsupportedNodeError for MemberExpression.

---

# First complete vertical — TRUE

Use real pipeline:

```text
Lexer
 ↓
Parser.parse_program()
 ↓
Interpreter.evaluate()
```

Source:

```ars
#target: 20

value: 10
result: value * 2

if result = target:
    print("works")
else:
    print("failed")
```

Verify:

```text
output == ["works"]
```

and Scope values/constant metadata.

---

# First complete vertical — FALSE

Change target to 30.

Verify:

```text
output == ["failed"]
```

---

# ELIF vertical

Use:

```ars
#healthy: 200
#critical: 500

code: 503

if code = healthy:
    print("healthy")
elif code >= critical:
    print("critical")
else:
    print("unknown")
```

Expected:

```text
critical
```

---

# Existing regression

All TASK 030–032 tests must remain green:

```text
Scope
runtime values
Program
operators
assignments
constants
calls
built-in print
```

All Parser tests remain green.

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

- MemberExpression runtime;
- member resolution;
- getattr bridging;
- network objects;
- user-defined functions;
- FunctionDeclaration;
- ReturnStatement;
- function scopes;
- ForStatement;
- LoopStatement;
- BreakStatement;
- ContinueStatement;
- Collect;
- Except;
- When;
- WARN values;
- resilient error propagation;
- files;
- processes;
- HTTP;
- concurrency;
- CLI execution command.

Do not implement the next milestone.

---

# Completion criteria

The task is complete when:

1. Block evaluates sequentially.
2. Block does not automatically create Scope.
3. Block returns final statement result or None.
4. IfStatement evaluates its condition once.
5. IF executes only when selected.
6. ELIF conditions evaluate in order.
7. first matching ELIF wins.
8. later ELIF conditions short-circuit.
9. ELSE executes only if no previous branch matched.
10. unselected branch bodies are never evaluated.
11. condition semantics reuse existing ARS boolean/truthiness policy.
12. Python truthiness is not silently substituted.
13. conditional branches use the specified/fallback Scope policy.
14. assignments/constants/calls work inside selected branches.
15. runtime errors inside a selected branch propagate normally.
16. runtime errors are not interpreted as false conditions.
17. nested IF executes naturally.
18. Program continues correctly after completed IF.
19. first complete source→output vertical succeeds.
20. MemberExpression remains unsupported.
21. functions/loops/WARN remain unsupported.
22. execution stays async and sequential.
23. no eval/exec/compile/transpilation exists.
24. full project test suite passes.
25. no next milestone was implemented.

---

# Completion response

Report:

## Implemented

Exact Block and IfStatement evaluation behavior.

## Files changed

Exact files changed.

## Tests

Exact command and result.

## Condition semantics

State exact boolean/truthiness rule used.

## Scope semantics

State whether IF branches execute:

```text
same active Scope
```

or another behavior explicitly required by ARS 0.0.1.

Explain the source of that choice.

## Branch execution

Confirm:

- condition evaluated once;
- ELIF ordered;
- first match wins;
- ELSE fallback only;
- unselected conditions/bodies are not evaluated.

## Block semantics

State Block result behavior and confirm Block itself does not automatically create a Scope unless authoritative specification requires otherwise.

## First vertical

Confirm successful execution of:

```ars
#target: 20

value: 10
result: value * 2

if result = target:
    print("works")
else:
    print("failed")
```

and exact output.

## Unsupported runtime

Confirm MemberExpression, functions, loops and WARN remain unsupported.

## Ambiguities

Report any ARS 0.0.1 ambiguity/conflict involving:

- IF branch scope;
- truthiness;
- Block result;
- IfStatement result.

Do not silently invent policy beyond the authorized fallback.

## Current pipeline

```text
SOURCE ✅
 ↓
LEXER ✅
 ↓
TOKENS ✅
 ↓
PARSER ✅
 ↓
AST ✅
 ↓
ASYNC INTERPRETER ✅
 ├── values/operators ✅
 ├── scopes ✅
 ├── assignments/constants ✅
 ├── calls ✅
 ├── built-in print ✅
 ├── Block ✅
 └── if / elif / else ✅
 ↓
OUTPUT ✅

MEMBER RUNTIME ❌
USER FUNCTIONS ❌
LOOPS ❌
WARN / EXCEPT ❌
```

## Next milestone

`Runtime: MemberExpression and ARS object/member model foundation`

Do not implement it.
