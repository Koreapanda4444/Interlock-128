"""Exact QF_BV value model. No differential-probability multiplication."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import hashlib
import struct
import z3

S=(12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2)


def constant(x):return z3.BitVecVal(x,32)


def sbox_nibble(x):
    result=z3.BitVecVal(S[15],4)
    for index in reversed(range(15)):
        result=z3.If(x==z3.BitVecVal(index,4),z3.BitVecVal(S[index],4),result)
    return result


def substitute(x):
    return z3.Concat(*(sbox_nibble(z3.Extract(4*n+3,4*n,x)) for n in reversed(range(8))))


def linear(x):return x ^ z3.RotateLeft(x,3) ^ z3.RotateLeft(x,17)


def fs(x,k):return linear(substitute(x^k))


def fm(x,k):
    y=substitute(x^k)
    u=y+z3.RotateLeft(k,9)
    v=z3.RotateLeft(y^k,7)
    w=z3.RotateLeft(u+v,11)^z3.RotateLeft(y&z3.RotateLeft(k,3),19)
    return linear(substitute(w^z3.RotateLeft(k,13)))


def forward(state,key):
    a,b,c,d=state
    a=a^fs(b,key[0])
    c=c^fm(d,key[1])
    b=b^fm(c,key[2])
    d=d^fs(a,key[3])
    return (z3.RotateLeft(c,5),z3.RotateLeft(a,13),z3.RotateLeft(d,21),z3.RotateLeft(b,27))


def reverse(state,key):
    c=z3.RotateRight(state[0],5);a=z3.RotateRight(state[1],13)
    d=z3.RotateRight(state[2],21);b=z3.RotateRight(state[3],27)
    d=d^fs(a,key[3]);b=b^fm(c,key[2]);c=c^fm(d,key[1]);a=a^fs(b,key[0])
    return (a,b,c,d)


def schedule_from_master(key):
    if len(key)!=32:raise ValueError('32-byte concrete master key required')
    words=struct.unpack('<112I',hashlib.shake_256(b'Interlock-128/roundkeys\0'+key).digest(448))
    return tuple(tuple(words[4*r:4*r+4]) for r in range(28))


def keys_for(rounds,master=None):
    if not 0<=rounds<=28:raise ValueError('prefix outside0..28')
    if master is None:return [[z3.BitVec(f'rk_{r}_{j}',32) for j in range(4)] for r in range(rounds)]
    return [[constant(x) for x in row] for row in schedule_from_master(master)[:rounds]]


def encrypt(state,keys):
    for key in keys:state=forward(state,key)
    return state


def decrypt(state,keys):
    for key in reversed(keys):state=reverse(state,key)
    return state


def evaluate(values):return tuple(z3.simplify(v).as_long() for v in values)


def paired(rounds,difference,master=None):
    p=tuple(z3.BitVec(f'p_{i}',32) for i in range(4))
    q=tuple(x^constant(d) for x,d in zip(p,difference))
    keys=keys_for(rounds,master)
    left=encrypt(p,keys);right=encrypt(q,keys)
    return p,keys,left,right
