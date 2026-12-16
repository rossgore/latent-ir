# Design and research framing

## From an inventory to a program

The unit of evidence is a **component behavior**, not a category label. An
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
not enough: the tests compare every 3×3 input against a count-based oracle,
vary visit order, and check a larger translating pattern. The branch-based
and padded formulations make the same boundary decision in different
ways. Their requirements differ, but the result must agree. That is a
concrete example of why we describe a contract separately from how it is
realized.

## Designing versus finding

The longer-term goal is to understand why some latent computations are
easy to assemble once the relevant behaviors are known, yet difficult
to find from a description of a system. We should not infer this asymmetry
from one successful demo. To study it, record the work of finding and
checking candidate behaviors separately from the work of composing them:
include rejected candidates, evidence checked, manual decisions, and
elapsed time where measured. The eventual question is whether structural
properties explain difficulty, rather than obfuscation or a list of
known cases. No discovery pipeline or complexity result is claimed here.

## Different levels of resolution

A codified protocol presents fine-grained transitions and state. A system
architecture presents coarser interfaces: a worker produces data, a
coordinator decides when it is publishable, and a reader observes a
committed snapshot. The low-level gadgets need not look the same. What
transfers is the obligation to name the state, specify who changes it,
state an invariant, and distinguish verified behavior from assumptions.
The guarded-write example isolates the smallest version of that idea.
It is not a model of timing, concurrency, trust, or an entire architecture.
