import unittest

from examples.basics import CHECKSUM, COPY, GUARDED_WRITE
from latent_ir import (Add, BinOp, Branch, Const, Fail, Load, Loop, Program,
                       Region, Set, StaticError, Store, Var, execute, requirements)


class LanguageTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(execute(COPY, {'source': b'IR!!'})[1]['destination'], b'IR!!')
        for flag, code, output in ((1, 0, 42), (0, 101, 0), (2, 2, 0)):
            status, state = execute(GUARDED_WRITE, {'ready': bytes([flag])})
            self.assertEqual((status, state['published'][0]), (code, output))
        for n, code, total in ((0, 0, 0), (4, 0, 10), (7, 150, 21)):
            status, state = execute(CHECKSUM, {'source': bytes((n, 1, 2, 3, 4, 5, 6))})
            self.assertEqual((status, state['checksum'][0]), (code, total))
        self.assertEqual(requirements(CHECKSUM), ('LOOP', 'BRANCH', 'MEM_LOAD',
                                                  'MEM_STORE', 'ARITH', 'FAIL'))

    def test_loop_is_ordered_count_is_captured(self):
        p = Program((Region('out', 3),), ('n',), (
            Set('n', Const(3)),
            Loop('i', Var('n'), (
                Store('out', Var('i'), Var('n')),
                Set('n', Add(Var('n'), Const(1))),
            )),
        ))
        self.assertEqual(execute(p), (0, {'out': bytes((3, 4, 5))}))

    def test_zero_and_negative_counts(self):
        for count, status in ((0, 0), (-1, 1)):
            p = Program((), (), (Loop('i', Const(count), (Fail(200),)),))
            self.assertEqual(execute(p), (status, {}))

    def test_failure_retains_completed_writes_and_stops(self):
        p = Program((Region('out', 3),), (), (
            Loop('i', Const(3), (
                Branch(BinOp('eq', Var('i'), Const(1)), (Fail(203),)),
                Store('out', Var('i'), Const(42)),
            )),
            Store('out', Const(2), Const(43)),
        ))
        self.assertEqual(execute(p), (203, {'out': b'\x2a\0\0'}))

    def test_branch_runs_only_the_selected_path(self):
        for cond, expected in ((1, 7), (0, 9)):
            p = Program((Region('out', 1),), (), (
                Branch(Const(cond), (Store('out', Const(0), Const(7)),),
                       (Store('out', Const(0), Const(9)),)),
            ))
            self.assertEqual(execute(p), (0, {'out': bytes([expected])}))
        p = Program((), (), (Branch(Const(0), (Fail(123),)),))
        self.assertEqual(execute(p), (0, {}))

    def test_numeric_contracts(self):
        p = Program((Region('out', 4),), (), (
            Store('out', Const(0), Add(Const(0xFFFFFFFF), Const(2))),
            Store('out', Const(1), BinOp('lt_s', Const(0x80000000), Const(0))),
            Store('out', Const(2), BinOp('lt_u', Const(0x80000000), Const(0))),
            Store('out', Const(3), BinOp('shr_u', Const(0x80000000), Const(63))),
        ))
        self.assertEqual(execute(p), (0, {'out': bytes((1, 1, 0, 1))}))

    def test_bounds_and_input_contract(self):
        p = Program((Region('out', 1),), (), (Store('out', Const(-1), Const(7)),))
        self.assertEqual(execute(p), (3, {'out': b'\0'}))
        for inputs in ({'source': b'longer'}, {'destination': b'x'}, {'source': [0]}):
            with self.assertRaises(ValueError):
                execute(COPY, inputs)
        p = Program((Region('inp', 4, init=b'abcd', role='input'),), (), ())
        self.assertEqual(execute(p, {'inp': b'x'})[1]['inp'], b'xbcd')

    def test_static_errors(self):
        bad = (
            lambda: Program((), (), (Loop('i', Const(1), (Set('i', Const(0)),)),)),
            lambda: Program((), ('x',), (Set('x', Var('i')),)),
            lambda: Program((), (), (Branch(True, ()),)),
            lambda: Program((), (), (Loop('i', Const(1), []),)),
            lambda: Program((Region('r', 1, role='const'),), (),
                            (Store('r', Const(0), Const(1)),)),
            lambda: Program((), (), (Fail(2),)),
            lambda: Program([], (), ()),
        )
        for factory in bad:
            with self.assertRaises(StaticError):
                factory()
