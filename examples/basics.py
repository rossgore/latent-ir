"""Three small IR programs: copy, guarded write, and bounded byte checksum."""
from latent_ir import (Add, Branch, Const, Eq, Fail, Load, Loop, Program,
                       Region, Set, Store, Var, execute, requirements)

COPY = Program(
    (Region('source', 4, role='input'), Region('destination', 4, role='output')),
    (),
    (Loop('i', Const(4), (
        Store('destination', Var('i'), Load('source', Var('i'))),
    )),),
    name='copy',
)

GUARDED_WRITE = Program(
    (Region('ready', 1, role='input'), Region('published', 1, role='output')),
    (),
    (Branch(Load('ready', Const(0)),
            (Store('published', Const(0), Const(42)),),
            (Fail(101),)),),
    name='guarded-write',
)

# The byte at index 0 is the requested count; the next six bytes are data.
# A seventh requested iteration fails before reading beyond the payload.
CHECKSUM = Program(
    (Region('source', 7, role='input'), Region('checksum', 1, role='output')),
    ('total',),
    (Loop('i', Load('source', Const(0)), (
        Branch(Eq(Var('i'), Const(6)), (Fail(150),)),
        Set('total', Add(Var('total'), Load('source', Add(Var('i'), Const(1))))),
        Store('checksum', Const(0), Var('total')),
    )),),
    name='byte-checksum',
)


def main():
    cases = (
        (COPY, {'source': b'IR!!'}, 'destination'),
        (GUARDED_WRITE, {'ready': b'\x01'}, 'published'),
        (GUARDED_WRITE, {'ready': b'\x00'}, 'published'),
        (CHECKSUM, {'source': bytes((4, 1, 2, 3, 4, 5, 6))}, 'checksum'),
        (CHECKSUM, {'source': bytes((7, 1, 2, 3, 4, 5, 6))}, 'checksum'),
    )
    for program, inputs, out in cases:
        status, memory = execute(program, inputs)
        print(f'{program.name}: status={status}, {out}={list(memory[out])}, '
              f'requirements={", ".join(requirements(program))}')


if __name__ == '__main__':
    main()
