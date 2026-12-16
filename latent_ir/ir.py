"""Language objects: a small structured IR with explicit LOOP and BRANCH.

Values are 32-bit integers with two's-complement wraparound. Memory is a set
of named byte regions. Programs are trees of statements; there is no jump,
break, or return, so control flow is only sequence, LOOP, BRANCH, and FAIL.

Contracts (checked by the standalone conformance suite):

LOOP(var, count, body)
  * count is evaluated exactly once, before any iteration.
  * a negative count is rejected (error code ERR_NEGATIVE_COUNT) before the
    body runs.
  * the body runs once per index 0 .. count-1, in ascending order; a zero
    count never runs the body.
  * the body cannot assign the loop variable, and the loop variable cannot be
    read outside its loop (static checks).
  * no early exit or condition-controlled repetition.
  * if the body fails, the failure propagates unchanged and no further
    iteration, and no later statement, runs.

BRANCH(cond, then, else)
  * cond is evaluated exactly once and must be 0 or 1; any other value is
    rejected (ERR_NON_BOOLEAN) before either path runs.
  * exactly one path runs: `then` for 1, `else` for 0.
  * if the selected path fails, the failure propagates; the other path is
    never tried as a fallback.

FAIL(code)  aborts the whole program with a user code >= USER_CODE_BASE.
Loads and stores outside a region abort with ERR_OUT_OF_BOUNDS.
"""
from dataclasses import dataclass
from typing import Optional, Tuple

ERR_NEGATIVE_COUNT = 1
ERR_NON_BOOLEAN = 2
ERR_OUT_OF_BOUNDS = 3
USER_CODE_BASE = 100

BINOPS = ('add', 'sub', 'mul', 'and', 'or', 'xor', 'shl', 'shr_u',
          'eq', 'ne', 'lt_s', 'lt_u', 'gt_u', 'ge_u')


class Expr:
    pass


class Stmt:
    pass


@dataclass(frozen=True)
class Const(Expr):
    value: int


@dataclass(frozen=True)
class Var(Expr):
    name: str


@dataclass(frozen=True)
class Load(Expr):
    region: str
    index: Expr


@dataclass(frozen=True)
class BinOp(Expr):
    op: str
    left: Expr
    right: Expr


def Add(a, b): return BinOp('add', a, b)
def Mul(a, b): return BinOp('mul', a, b)
def Or(a, b): return BinOp('or', a, b)
def Shl(a, b): return BinOp('shl', a, b)
def Eq(a, b): return BinOp('eq', a, b)


@dataclass(frozen=True)
class Set(Stmt):
    var: str
    value: Expr


@dataclass(frozen=True)
class Store(Stmt):
    region: str
    index: Expr
    value: Expr


@dataclass(frozen=True)
class Loop(Stmt):
    var: str
    count: Expr
    body: Tuple[Stmt, ...]


@dataclass(frozen=True)
class Branch(Stmt):
    cond: Expr
    then: Tuple[Stmt, ...]
    orelse: Tuple[Stmt, ...] = ()


@dataclass(frozen=True)
class Fail(Stmt):
    code: int


@dataclass(frozen=True)
class Region:
    name: str
    size: int
    init: Optional[bytes] = None   # constant data; None means zero-filled
    role: str = 'scratch'           # 'input', 'output', 'const', 'scratch'


@dataclass(frozen=True)
class Program:
    regions: Tuple[Region, ...]
    locals: Tuple[str, ...]
    body: Tuple[Stmt, ...]
    name: str = 'program'

    def __post_init__(self):
        validate(self)

    def region(self, name):
        for r in self.regions:
            if r.name == name:
                return r
        raise KeyError(name)


class StaticError(ValueError):
    """The program is rejected before any backend runs it."""


def _identifier(name):
    return type(name) is str and name.isidentifier()


def validate(program):
    if type(program.regions) is not tuple or type(program.locals) is not tuple:
        raise StaticError('regions and locals must be tuples')
    names = set()
    for r in program.regions:
        if not isinstance(r, Region) or not _identifier(r.name) or r.name in names:
            raise StaticError('bad or duplicate region %r' % (r,))
        if type(r.size) is not int or r.size <= 0:
            raise StaticError('region %s needs a positive size' % r.name)
        if r.init is not None and (type(r.init) is not bytes or len(r.init) != r.size):
            raise StaticError('region %s init must be %d bytes' % (r.name, r.size))
        if r.role not in ('input', 'output', 'const', 'scratch'):
            raise StaticError('region %s has unknown role %r' % (r.name, r.role))
        names.add(r.name)
    if not all(map(_identifier, program.locals)) or len(set(program.locals)) != len(program.locals):
        raise StaticError('locals must be unique identifiers')
    declared_loop_vars = set()
    const_regions = {r.name for r in program.regions if r.role == 'const'}

    def expr(e, scope):
        if isinstance(e, Const):
            if type(e.value) is not int or not -2**31 <= e.value < 2**32:
                raise StaticError('constant out of 32-bit range: %r' % (e.value,))
        elif isinstance(e, Var):
            if e.name not in scope and e.name not in program.locals:
                raise StaticError('variable %r is not in scope' % (e.name,))
        elif isinstance(e, Load):
            if e.region not in names:
                raise StaticError('unknown region %r' % (e.region,))
            expr(e.index, scope)
        elif isinstance(e, BinOp):
            if e.op not in BINOPS:
                raise StaticError('unknown operator %r' % (e.op,))
            expr(e.left, scope); expr(e.right, scope)
        else:
            raise StaticError('not an expression: %r' % (e,))

    def block(stmts, scope):
        if type(stmts) is not tuple:
            raise StaticError('a body must be a tuple of statements, got %r' % (type(stmts).__name__,))
        for s in stmts:
            stmt(s, scope)

    def stmt(s, scope):
        if isinstance(s, Set):
            if s.var in scope:
                raise StaticError('loop variable %r cannot be assigned' % (s.var,))
            if s.var not in program.locals:
                raise StaticError('assignment to undeclared local %r' % (s.var,))
            expr(s.value, scope)
        elif isinstance(s, Store):
            if s.region not in names:
                raise StaticError('unknown region %r' % (s.region,))
            if s.region in const_regions:
                raise StaticError('region %r is constant' % (s.region,))
            expr(s.index, scope); expr(s.value, scope)
        elif isinstance(s, Loop):
            if not _identifier(s.var) or s.var in program.locals or s.var in declared_loop_vars:
                raise StaticError('loop variable %r must be fresh and unique' % (s.var,))
            declared_loop_vars.add(s.var)
            expr(s.count, scope)                 # count cannot see its own index
            block(s.body, scope | {s.var})
        elif isinstance(s, Branch):
            expr(s.cond, scope)
            block(s.then, scope); block(s.orelse, scope)
        elif isinstance(s, Fail):
            if type(s.code) is not int or not USER_CODE_BASE <= s.code < 2**31:
                raise StaticError('FAIL codes must be integers >= %d' % USER_CODE_BASE)
        else:
            raise StaticError('not a statement: %r' % (s,))

    block(program.body, frozenset())


def requirements(program):
    """Language operations a backend must realize to run this program."""
    found = set()

    def expr(e):
        if isinstance(e, Load):
            found.add('MEM_LOAD'); expr(e.index)
        elif isinstance(e, BinOp):
            found.add('ARITH'); expr(e.left); expr(e.right)

    def walk(stmts):
        for s in stmts:
            if isinstance(s, Set):
                expr(s.value)
            elif isinstance(s, Store):
                found.add('MEM_STORE'); expr(s.index); expr(s.value)
            elif isinstance(s, Loop):
                found.add('LOOP'); expr(s.count); walk(s.body)
            elif isinstance(s, Branch):
                found.add('BRANCH'); expr(s.cond); walk(s.then); walk(s.orelse)
            elif isinstance(s, Fail):
                found.add('FAIL')

    walk(program.body)
    order = ('LOOP', 'BRANCH', 'MEM_LOAD', 'MEM_STORE', 'ARITH', 'FAIL')
    return tuple(op for op in order if op in found)
