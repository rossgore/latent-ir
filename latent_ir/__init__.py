"""Public objects for constructing and running latent-computation models."""
from .ir import (Add, BinOp, Branch, Const, Eq, Fail, Load, Loop, Mul, Or,
                 Program, Region, Set, Shl, StaticError, Store, Var, requirements)
from .ir_interpreter import execute

__all__ = [
    'Add', 'BinOp', 'Branch', 'Const', 'Eq', 'Fail', 'Load', 'Loop', 'Mul', 'Or',
    'Program', 'Region', 'Set', 'Shl', 'StaticError', 'Store', 'Var', 'requirements',
    'execute',
]
