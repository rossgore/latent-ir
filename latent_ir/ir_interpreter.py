"""Python reference interpreter for the IR. Host-supplied by definition."""
from .ir import (Const, Var, Load, BinOp, Set, Store, Loop, Branch, Fail,
                ERR_NEGATIVE_COUNT, ERR_NON_BOOLEAN, ERR_OUT_OF_BOUNDS)

M = 0xFFFFFFFF


def wrap(x):
    x &= M
    return x - (1 << 32) if x >= 1 << 31 else x


class LanguageError(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__('program aborted with code %d' % code)


def _binop(op, a, b):
    ua, ub = a & M, b & M
    if op == 'add': return wrap(a + b)
    if op == 'sub': return wrap(a - b)
    if op == 'mul': return wrap(a * b)
    if op == 'and': return wrap(ua & ub)
    if op == 'or': return wrap(ua | ub)
    if op == 'xor': return wrap(ua ^ ub)
    if op == 'shl': return wrap(ua << (ub & 31))
    if op == 'shr_u': return wrap(ua >> (ub & 31))
    if op == 'eq': return int(ua == ub)
    if op == 'ne': return int(ua != ub)
    if op == 'lt_s': return int(a < b)
    if op == 'lt_u': return int(ua < ub)
    if op == 'gt_u': return int(ua > ub)
    if op == 'ge_u': return int(ua >= ub)
    raise AssertionError(op)


def execute(program, inputs=None):
    """Run once. Returns (status, memory) where status 0 means success and
    memory maps region name -> bytes as it stood when execution ended."""
    memory = {r.name: bytearray(r.init if r.init is not None else bytes(r.size))
              for r in program.regions}
    for name, data in ({} if inputs is None else inputs).items():
        region = program.region(name)
        if region.role != 'input' or type(data) is not bytes or len(data) > region.size:
            raise ValueError(f'expected bytes fitting the input region {name!r}')
        memory[name][:len(data)] = data
    env = {name: 0 for name in program.locals}

    def index(region, e):
        i = ev(e) & M
        if i >= len(memory[region]):
            raise LanguageError(ERR_OUT_OF_BOUNDS)
        return i

    def ev(e):
        if isinstance(e, Const): return wrap(e.value)
        if isinstance(e, Var): return env[e.name]
        if isinstance(e, Load): return memory[e.region][index(e.region, e.index)]
        if isinstance(e, BinOp): return _binop(e.op, ev(e.left), ev(e.right))
        raise AssertionError(e)

    def run(stmts):
        for s in stmts:
            if isinstance(s, Set):
                env[s.var] = ev(s.value)
            elif isinstance(s, Store):
                i = index(s.region, s.index)
                memory[s.region][i] = ev(s.value) & 0xFF
            elif isinstance(s, Loop):
                count = ev(s.count)          # evaluated once
                if count < 0:
                    raise LanguageError(ERR_NEGATIVE_COUNT)
                for i in range(count):
                    env[s.var] = i
                    run(s.body)              # an exception ends the loop here
                env.pop(s.var, None)
            elif isinstance(s, Branch):
                c = ev(s.cond)               # evaluated once
                if c not in (0, 1):
                    raise LanguageError(ERR_NON_BOOLEAN)
                run(s.then if c == 1 else s.orelse)
            elif isinstance(s, Fail):
                raise LanguageError(s.code)

    try:
        run(program.body)
        status = 0
    except LanguageError as exc:
        status = exc.code
    return status, {k: bytes(v) for k, v in memory.items()}


class InterpreterBackend:
    name = 'python-reference'

    def execute_many(self, program, cases):
        return [execute(program, inputs) for inputs in cases]
