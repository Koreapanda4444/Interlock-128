"""Exact symbolic operators against the independently implemented Python/C paths."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import z3
from research.structural.bitvectors import constant, decrypt, encrypt, evaluate, fm, keys_for, schedule_from_master, substitute
from research.common.oracle import BatchOracle

ROOT=_REPO_ROOT

from tests import reference as reference


def check(driver):
    batch=BatchOracle(driver);checked=0
    x=z3.BitVec('independent_sbox_input',32)
    expression=substitute(x)
    for position in range(8):
        for value in range(16):
            block=(0xa5a5a5a5&~(15<<(4*position)))|(value<<(4*position))
            actual=z3.simplify(z3.substitute(expression,(x,constant(block)))).as_long()
            if actual!=reference.substitute(block):raise AssertionError('symbolic S-box mismatch')
            checked+=1
    for index in range(3):
        key=bytes(32) if index==0 else bytes([255])*32 if index==1 else bytes(range(32))
        schedule=schedule_from_master(key)
        if schedule!=reference.round_keys(key):raise AssertionError('SHAKE schedule interpretation mismatch')
        for rounds in (0,1,2,3,4,5,6,8,28):
            plain=bytes(16) if index==0 else hashlib.shake_256(bytes([index,rounds])).digest(16)
            expected=reference.encrypt_prefix(plain,schedule,rounds)
            keys=keys_for(rounds,key)
            values=evaluate(encrypt(tuple(map(constant,struct.unpack('<4I',plain))),keys))
            actual=struct.pack('<4I',*values)
            if actual!=expected or actual!=batch.crypt(key,rounds,plain):raise AssertionError('exact forward value mismatch')
            recovered=struct.pack('<4I',*evaluate(decrypt(tuple(map(constant,values)),keys)))
            if recovered!=plain:raise AssertionError('exact inverse mismatch')
            checked+=1
    for a in (0,1,0x7fffffff,0x80000000,0xfffffffe,0xffffffff):
        for k in (0,1,0x80000001,0xffffffff):
            if z3.simplify(fm(constant(a),constant(k))).as_long()!=reference.fm(a,k):
                raise AssertionError('FM carry/AND boundary mismatch')
            checked+=1
    return {'status':'passed','exact_operator_cases':checked,'z3_version':z3.get_version_string(),
            'model':'exact original values in 32-bit modular bitvectors; symbolic nibble If table, independent of C ANF',
            'scope':'finite cross-checks, not a meta-proof of every model implementation path'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--driver',type=Path,required=True)
    print(json.dumps(check(p.parse_args().driver)))
