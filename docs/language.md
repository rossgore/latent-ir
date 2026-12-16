# Language reference

## Program and memory

`Program(regions, locals, body, name="program")` takes three tuples: region
declarations, names of mutable locals, and statements. Names are Python-style
identifiers. The name is descriptive metadata; it has no execution semantics.
Each run gets fresh region memory, and every local starts at zero.

`Region(name, size, init=None, role="scratch")` declares a fixed positive
number of bytes. An initializer must be a `bytes` value of that exact length;
otherwise the region begins zero-filled. Roles are `input`, `output`,
`scratch`, and `const`. Only `const` disallows IR stores. In the standalone
runner, only `input` regions may receive a host-provided byte prefix, and
the prefix must fit. Any remaining bytes retain their initializer or zero
value. Input and output roles are not access-control or trust boundaries.

## Expressions

| Object | Meaning |
|---|---|
| `Const(value)` | An integer literal in the range from −2³¹ to 2³²−1, normalized to a 32-bit value. Python Booleans are not literals. |
| `Var(name)` | Read a declared local or the in-scope loop index. |
| `Load(region, index)` | Evaluate the index as an unsigned 32-bit byte offset and return the unsigned byte. An out-of-range offset fails with status 3. |
| `BinOp(op, left, right)` | Evaluate operands left to right and apply the operation below. These are eager expressions, including bitwise AND and OR. |

- **Arithmetic:** `add`, `sub`, and `mul` wrap modulo 2³².
- **Bitwise:** `and`, `or`, `xor`, `shl`, and `shr_u`. Shift counts use their low five bits; right shift fills with zeros.
- **Comparison:** `eq`, `ne`, `lt_s`, `lt_u`, `gt_u`, and `ge_u` produce exactly 0 or 1. `lt_s` is signed; operators ending in `_u` are unsigned.

`Add`, `Mul`, `Or`, `Shl`, and `Eq` are convenience constructors for
`BinOp`, not separate instructions.

## Statements

| Object | Meaning |
|---|---|
| `Set(name, value)` | Evaluate an expression and assign a declared mutable local. |
| `Store(region, index, value)` | Check the index first, then evaluate the value and write its low eight bits. |
| `Loop(index, count, body)` | Evaluate the signed count once, then run the body once per ascending index from zero. Zero skips the body; a negative count fails before it runs. The read-only index is scoped to the body, and its name must be unique within the program and distinct from its locals. |
| `Branch(condition, then, orelse=())` | Evaluate the condition once. Execute only `then` for 1, or only `orelse` for 0. Any other value fails before either path. There is no fallback when the chosen path fails. |
| `Fail(code)` | Immediately stop the whole program with a user code from 100 through 2³¹−1. |

Bodies are tuples of statement objects, including one-element tuples with
a trailing comma. There are no callbacks, jumps, recursion, early exits,
returns, or unbounded while-loops in the IR. The reference interpreter has
no execution quota; a valid program with large or nested loop bounds can
still do substantial work. Run trusted examples rather than treating it
as a sandbox for untrusted input.

## Validation and run result

Invalid IR, such as a write to a constant region or an out-of-scope
variable, raises `StaticError` when the program is constructed. Bad
launcher inputs, such as an unknown region or oversized input, raise
Python exceptions and are not IR statuses.

`execute(program, inputs=None)` returns `(status, memory)`. Memory is a
dictionary mapping region names to immutable bytes. Prior writes remain
visible after failure; this is **not rollback**. Later statements and
iterations do not run.

| Status | Meaning |
|---|---|
| 0 | Completed successfully |
| 1 | Negative loop count |
| 2 | Branch condition not 0 or 1 |
| 3 | Region offset out of bounds |
| 100 through 2³¹−1 | Explicit failure code |
