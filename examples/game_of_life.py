"""Run finite Game of Life patterns through one shared IR generation builder."""
import argparse

from latent_ir.life import all_dead, center_copy, generation_program, rule_table, step

RULES = {'life': rule_table, 'center-copy': center_copy, 'all-dead': all_dead}
PATTERNS = {
    'block': (6, ((2, 2), (2, 3), (3, 2), (3, 3))),
    'blinker': (3, ((1, 0), (1, 1), (1, 2))),
    'toad': (6, ((2, 2), (2, 3), (2, 4), (3, 1), (3, 2), (3, 3))),
    'glider': (8, ((1, 2), (2, 3), (3, 1), (3, 2), (3, 3))),
}


def initial(pattern):
    side, points = PATTERNS[pattern]
    return side, from_points(side, points)


def from_points(side, points):
    board = bytearray(side * side)
    for y, x in points:
        board[y * side + x] = 1
    return bytes(board)


def render(board, side):
    return '\n'.join(''.join('#' if b else '.' for b in board[i:i + side])
                     for i in range(0, len(board), side))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pattern', nargs='?', choices=PATTERNS, default='blinker')
    parser.add_argument('--steps', type=int, default=4)
    parser.add_argument('--boundary', choices=('padded', 'branch'), default='padded')
    parser.add_argument('--rule', choices=RULES, default='life')
    parser.add_argument('--reverse', action='store_true', help='visit cells in reverse order')
    args = parser.parse_args()
    if args.steps < 0:
        parser.error('--steps must be nonnegative')
    side, board = initial(args.pattern)
    program = generation_program(RULES[args.rule](), args.boundary, side=side)
    order = tuple(reversed(range(side * side))) if args.reverse else None
    for generation in range(args.steps + 1):
        print(f'Generation {generation}\n{render(board, side)}\n')
        if generation < args.steps:
            board = step(program, board, order)


if __name__ == '__main__':
    main()
