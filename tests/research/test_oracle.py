"""Compare the batching path to independent Python and the legacy driver."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import command_arg as _command_arg
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from research.common.oracle import BatchOracle

ROOT = _REPO_ROOT

from tests import reference as reference


def check(driver):
    oracle = BatchOracle(driver)
    cases = 0
    for index in range(3):
        key,block = reference.test_case(index)
        blocks = [block,bytes(16),bytes([255])*16,bytes.fromhex('ffffffff000000000100000000000080')]
        schedule = reference.round_keys(key)
        material = struct.pack('<112I',*(x for r in schedule for x in r))
        for rounds in range(29):
            expected = b''.join(reference.encrypt_prefix(b,schedule,rounds) for b in blocks)
            for free in (False,True):
                actual = oracle.crypt(material if free else key,rounds,b''.join(blocks),free=free)
                if actual != expected or oracle.crypt(material if free else key,rounds,actual,decrypt=True,free=free) != b''.join(blocks):
                    raise AssertionError('master/free batch versus Python prefix mismatch')
                cases += len(blocks)
    raw = hashlib.shake_256(b'phase2-independent-free-test').digest(448)
    words = struct.unpack('<112I',raw);schedule = [words[i:i+4] for i in range(0,112,4)]
    for rounds in (1,2,3,4,5,6,8,28):
        block = hashlib.shake_256(bytes([rounds])).digest(16)
        if oracle.crypt(raw,rounds,block,free=True) != reference.encrypt_prefix(block,schedule,rounds):
            raise AssertionError('independent free-schedule mismatch')
    legacy = Path(driver).with_name('prefix_runner.exe' if sys.platform=='win32' else 'prefix_runner')
    lines = '\n'.join(f'enc {r} {bytes(32).hex()} {bytes(16).hex()}' for r in (1,3,8,28))+'\n'
    result = subprocess.run([str(_command_arg(legacy))],input=lines,text=True,capture_output=True,check=True)
    for r,line in zip((1,3,8,28),result.stdout.splitlines()):
        if oracle.crypt(bytes(32),r,bytes(16)).hex() != line: raise AssertionError('legacy mismatch')
    bad = subprocess.run([str(_command_arg(driver)),'master','enc','4'],input=bytes(47),capture_output=True)
    if bad.returncode == 0: raise AssertionError('partial block accepted')
    return {'status':'passed','prefix_block_comparisons':cases,'independent_free_schedules':True,
            'legacy_agrees':True,'malformed_rejected':True,'metrics':oracle.metrics}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--driver',type=Path,required=True)
    print(json.dumps(check(p.parse_args().driver),sort_keys=True))
