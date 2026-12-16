# Latent IR

Latent IR is a small, executable language for describing how component
behaviors combine into a computation. Its starting question is, "Given
an inventory of component behaviors, how do we state the computation we
intend to build, verify the result, and account for what actually did the
work?" This repository contains the language core, a Python reference
interpreter, and runnable examples.

## Why this language

A gadget is a component behavior with a contract, preconditions, effects,
and evidence. A weird machine is a computation assembled from behaviors
not originally designed to provide that computation together. We use
*latent computation* for the broader question of what behavior a system
can express through its components, beyond what their individual roles
suggest. An inventory tells us what was observed; a language tells us
what a proposed composition requires. Neither one substitutes for the other.

The project distinguishes designing from finding. Given a reviewed
inventory, we want designing and verifying a benign composition to be
systematic. 

## Quick start

From the repository root, use Python 3.9 or newer. 

```sh
python3 -m examples.basics
python3 -m examples.game_of_life blinker --steps 2
python3 -m examples.game_of_life glider --steps 4 --boundary branch --reverse
python3 -m unittest discover -s tests -v
```

The blinker starts horizontal, becomes vertical, and returns to horizontal.
The glider translates one cell diagonally after four generations. All patterns
use a finite square board with a dead exterior.

## Write a program

The language is an intermediate representation (IR) authored as Python
objects. Python builds the statement tree. It does not supply callbacks for
IR loop bodies or branches. The interpreter executes that tree.

```python
from latent_ir import Const, Load, Loop, Program, Region, Store, Var, execute, requirements

i = Var("i")
copy = Program(
    regions=(Region("src", 4, role="input"), Region("dst", 4, role="output")),
    locals=(),
    body=(Loop("i", Const(4), (Store("dst", i, Load("src", i)),)),),
    name="copy",
)

print(requirements(copy))  # ('LOOP', 'MEM_LOAD', 'MEM_STORE')
status, memory = execute(copy, {"src": b"life"})
assert status == 0 and memory["dst"] == b"life"
```

## More Information

- **[Design and research framing](docs/design.md):** Why the language is small, what the current examples establish, and what transfers to architecture-level models.
- **[Language reference](docs/language.md):** Program structure, arithmetic, control flow, validation, and failure semantics.
- **[Example walkthroughs](docs/examples.md):** How the simpler programs and Life patterns exercise the contracts.
- **[Verification](tests/):** Contract tests and pattern checks.
