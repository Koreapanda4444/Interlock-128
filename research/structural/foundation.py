"""New data domains and the actual frozen oracle, without rerunning an attack."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import hashlib
import struct
from research.common.structure_inputs import REF, master, stream, frozen


def run(ctx):
    checks=0
    for key_index in range(2):
        key=master(key_index);schedule=REF.round_keys(key)
        for rounds in (0,1,2,3,4,6,8,12,28):
            plain=stream('control',1,rounds,key_index,0,32)
            actual=ctx.oracle.crypt(key,rounds,plain)
            expected=b''.join(REF.encrypt_prefix(plain[i:i+16],schedule,rounds) for i in (0,16))
            assert actual==expected
            assert ctx.oracle.crypt(key,rounds,actual,decrypt=True)==plain
            checks+=2
    keys=[master(i) for i in range(32)];assert len(set(keys))==32
    labels=('discovery','same-key','new-key','replication','control')
    samples=[stream(label,1,4,0,0,1024) for label in labels]
    assert all(not(set(a[i:i+16] for i in range(0,1024,16)) & set(b[i:i+16] for i in range(0,1024,16))) for j,a in enumerate(samples) for b in samples[j+1:])
    expected=hashlib.shake_256(b'Interlock-128/phase3/v1.0\0key\0'+struct.pack('<5I',20261204,0,0,0,0)).digest(32)
    assert keys[0]==expected
    ctx.accept('foundation')
    return {'evidence':'empirical','prefix_C_Python_blocks':checks,'fresh_key_domain':True,
            'same_key_sample_labels_disjoint':True,'frozen':frozen(),'purpose':'implementation control, not new cryptanalysis'}
