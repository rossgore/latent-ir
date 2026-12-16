import unittest

from examples.game_of_life import PATTERNS, initial, from_points
from latent_ir import requirements
from latent_ir.life import all_dead, center_copy, generation_program, rule_table, step


def oracle(board, side):
    """Direct count-based rule, separate from the stencil and rule table."""
    out = bytearray(side * side)
    for y in range(side):
        for x in range(side):
            count = sum(board[j * side + i]
                        for j in range(max(y - 1, 0), min(y + 2, side))
                        for i in range(max(x - 1, 0), min(x + 2, side))
                        if (j, i) != (y, x))
            out[y * side + x] = int(count == 3 or (count == 2 and board[y * side + x]))
    return bytes(out)


class LifeTests(unittest.TestCase):
    def test_every_3x3_board_in_both_orders_and_formulations(self):
        programs = [generation_program(rule_table(), b) for b in ('padded', 'branch')]
        self.assertNotIn('BRANCH', requirements(programs[0]))
        self.assertIn('BRANCH', requirements(programs[1]))
        reverse = tuple(reversed(range(9)))
        for key in range(512):
            board = bytes((key >> i) & 1 for i in range(9))
            want = oracle(board, 3)
            for program in programs:
                self.assertEqual(step(program, board), want)
                self.assertEqual(step(program, board, reverse), want)

    def test_patterns_and_controls(self):
        for pattern, period in (('block', 1), ('blinker', 2), ('toad', 2), ('glider', 4)):
            side, base = initial(pattern)
            for boundary in ('padded', 'branch'):
                with self.subTest(pattern=pattern, boundary=boundary):
                    program = generation_program(rule_table(), boundary, side=side)
                    board = base
                    for _ in range(period):
                        nxt = step(program, board)
                        self.assertEqual(nxt, oracle(board, side))
                        if pattern in ('blinker', 'toad'):
                            self.assertNotEqual(nxt, board)
                        board = nxt
                    points = PATTERNS[pattern][1]
                    expected = (from_points(side, [(y + 1, x + 1) for y, x in points])
                                if pattern == 'glider' else base)
                    self.assertEqual(board, expected)
                    for rule, want in ((center_copy(), base), (all_dead(), bytes(side * side))):
                        self.assertEqual(step(generation_program(rule, boundary, side=side), base), want)

    def test_bad_inputs(self):
        p = generation_program(rule_table())
        with self.assertRaises(ValueError):
            step(p, bytes(9), [0] * 9)
        with self.assertRaises(ValueError):
            step(p, bytes([2]) * 9)
        with self.assertRaises(ValueError):
            generation_program(rule_table(), side=16)
