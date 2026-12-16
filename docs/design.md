# Design and research framing

## From an inventory to a program

The unit of evidence is a component behavior, not a category label. An
inventory entry should say what the behavior does, when it applies, what
state it can change, and what observation or documentation supports it.
Two entries in the same category may have incompatible contracts. An
operation in the language is a semantic requirement; it is not itself
proof that a component can satisfy it.

The design follows three steps. First, express the desired computation as
an explicit program. Second, walk that program to identify its requirements.
Third, check whether a proposed realization preserves the relevant contracts
and report what the host supplies. This repository implements the first
two steps and supplies a reference execution for checking program behavior.
It does not include an inventory resolver or a system-specific binding
layer. A reported requirement is not a discovered gadget.

| Design choice | Why it matters |
|---|---|
| Structured statement trees | A reader can inspect what a loop or branch will execute. There are no opaque callbacks, arbitrary jumps, or implicit fallback. |
| Named byte regions | Inputs, intermediate values, and outputs have visible locations. This makes ownership and data movement discussable rather than hidden in a runtime object. |
| Exact integer and failure semantics | A candidate realization must agree on edge cases, not just a successful demonstration. |
| Explicit, bounded iteration | The count and body are part of the program. A fixed iteration count can be unrolled, but that is different from a target executing a runtime loop. |
| Rule data separate from traversal | Changing a table should change the computation without rewriting its control flow. This is directly testable with the Life controls. |

`requirements(program)` is a static summary. It includes both paths of a
branch and bodies of zero-count loops. It groups operations rather than
proving their exact preconditions, and it does not say which statements
actually ran. A future attribution report should separate component-owned
operations, host work, operations eliminated by compilation, and unmet
requirements. None should be silently substituted for another.

## What Life gives us

Life requires a source snapshot, local computation, and a distinct output
snapshot. It is also independently checkable. A passing blinker video is
not enough. The tests compare every 3×3 input against a count-based oracle,
vary visit order, and check a larger translating pattern. The branch-based
and padded formulations make the same boundary decision in different
ways. Their requirements differ, but the result must agree. That is a
concrete example of why we describe a contract separately from how it is
realized.
