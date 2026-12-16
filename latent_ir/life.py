"""Conway's Game of Life written in the IR. Rule data plus one program builder.

Two formulations of a finite square generation with a dead exterior:
  'padded'  out-of-board neighbors point at a zero padding cell (no BRANCH).
  'branch'  out-of-board neighbors are marked 255 and a BRANCH supplies 0.
Both read only the `board` snapshot and write only the separate `next` board.
"""
from .ir import Program, Region, Loop, Branch, Set, Store, Load, Var, Const, Add, Mul, Or, Shl, Eq
from .ir_interpreter import execute, LanguageError

SIDE = 3
CELLS = SIDE * SIDE
EXTERIOR = 255


def rule_table():
    result = bytearray(512)
    for key in range(512):
        center = (key >> 4) & 1
        neighbors = bin(key).count("1") - center          # Python 3.9 compatible
        result[key] = int(neighbors == 3 or (center and neighbors == 2))
    return bytes(result)


def center_copy():
    return bytes((key >> 4) & 1 for key in range(512))


def all_dead():
    return bytes(512)


def stencil(cell, outside, side=SIDE):
    y, x = divmod(cell, side)
    return tuple(j * side + i if 0 <= j < side and 0 <= i < side else outside
                 for j in range(y - 1, y + 2) for i in range(x - 1, x + 2))


def generation_program(rule, boundary='padded', *, side=SIDE):
    if type(side) is not int or not 1 <= side <= 15:
        raise ValueError('side must be an integer from 1 to 15 for byte-indexed stencils')
    if type(rule) is not bytes or len(rule) != 512 or any(b > 1 for b in rule):
        raise ValueError('expected a binary 512-entry rule table')
    cells = side * side
    cell, key, j, bit = Var('cell'), Var('key'), Var('j'), Var('bit')
    i, b = Var('i'), Var('b')
    neighbour = Load('stencil', Add(Mul(cell, Const(9)), b))
    if boundary == 'padded':
        board = Region('board', cells + 1, role='input')          # padding stays 0
        table = bytes(n for c in range(cells) for n in stencil(c, cells, side))
        gather = (Set('key', Or(key, Shl(Load('board', neighbour), b))),)
        locals_ = ('cell', 'key')
    elif boundary == 'branch':
        board = Region('board', cells, role='input')
        table = bytes(n for c in range(cells) for n in stencil(c, EXTERIOR, side))
        gather = (Set('j', neighbour),
                  Branch(Eq(j, Const(EXTERIOR)),
                         (Set('bit', Const(0)),),
                         (Set('bit', Load('board', j)),)),
                  Set('key', Or(key, Shl(bit, b))))
        locals_ = ('cell', 'key', 'j', 'bit')
    else:
        raise ValueError('boundary must be padded or branch')
    body = (Loop('i', Const(cells), (                              # FOR_EACH_CELL
        Set('cell', Load('order', i)),
        Set('key', Const(0)),
        Loop('b', Const(9), gather),                               # GATHER_NEIGHBORHOOD
        Store('next', cell, Load('rule', key)),                    # RULE_LOOKUP + write
    )),)
    regions = (board,
               Region('order', cells, role='input'),
               Region('stencil', cells * 9, init=table, role='const'),
               Region('rule', 512, init=rule, role='const'),
               Region('next', cells, role='output'))
    return Program(regions, locals_, body, name='life-generation-' + boundary)


def step(program, board, order=None):
    """Validate Life inputs and execute one generation through the reference."""
    cells = program.region('next').size
    if type(board) is not bytes or len(board) != cells or any(b > 1 for b in board):
        raise ValueError('expected a binary board matching program dimensions')
    order = tuple(range(cells)) if order is None else tuple(order)
    if any(type(x) is not int for x in order) or sorted(order) != list(range(cells)):
        raise ValueError('expected a visit permutation')
    status, memory = execute(program, {'board': board, 'order': bytes(order)})
    if status:
        raise LanguageError(status)
    return memory['next']
