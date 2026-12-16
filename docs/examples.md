# Example walkthroughs

## Small programs

- **Copy:** The loop index appears in both the load and the store. Replace the count with zero to test the no-write case; the destination remains zero-filled.
- **Guarded write:** A ready value of 1 writes 42; 0 fails with code 101; 2 fails with code 2 before either continuation runs. This isolates a publication decision but does not model a queue or concurrent readers.
- **Byte checksum:** Input byte zero specifies how many following bytes to sum. A count of 4 for the sample payload produces 10. A count of 7 stops before reading beyond the six-byte payload, returning status 150 and retaining the partial result 21. The low byte is written after each addition.

Read [the example source](../examples/basics.py) and run `python3 -m
examples.basics` from the repository root.

## Game of Life

Every pattern uses the same generation builder in
[`latent_ir/life.py`](../latent_ir/life.py). The pattern supplies only the
starting board. For each cell, the IR gathers a nine-bit key in row-major
stencil order from the immutable-for-this-program current board. The
center is bit 4. A 512-byte binary table maps that key to the next bit.
The IR writes it to a separate `next` region. Python selects the initial
pattern, prints boards and feeds the next snapshot into a new invocation;
the per-cell computation runs in the IR.

Square boards up to 15×15 fit this example's byte-indexed stencil. The
two formulations differ at the edges: `padded` points outside neighbors
to a zero byte, and `branch` explicitly selects zero for a sentinel
index. Both use a dead exterior, not wraparound. Reversing the visit
order must not change the result because reads and writes are separate.

| Command argument | Expected behavior |
|---|---|
| `block --steps 2` | Same four-cell square at every step |
| `blinker --steps 2` | Horizontal, vertical, horizontal |
| `toad --steps 2` | Six-cell oscillator returns after two steps |
| `glider --steps 4` | The initial form reappears one row down and one column right |
| `toad --steps 2 --rule center-copy` | The starting board remains unchanged |
| `glider --steps 2 --rule all-dead` | All cells die at the first step |

Try appending `--boundary branch --reverse`. The output should remain the
same even though the program now contains a branch and visits the cells in a
different order. The automated test checks the two formulations and visit
orders on all 512 possible starting boards for 3×3.
