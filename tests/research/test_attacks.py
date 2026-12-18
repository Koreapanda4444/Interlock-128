"""Attacker information boundary and independent arbitrary-schedule controls."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import argparse
import ast
import hashlib
import inspect
import json
from pathlib import Path
import struct
from research.key_schedule.transcript_attack import filter_second_round_last_key
from research.common.oracle import BatchOracle
from research.key_schedule.two_round_recovery import inputs


def check(driver):
    source=_relocate(_REPO_ROOT / 'research/key_schedule/transcript_attack.py').read_text()
    parsed=ast.parse(source)
    imports=[n.names[0].name for n in ast.walk(parsed) if isinstance(n,ast.Import)]
    assert set(imports)=={'math','struct'}
    assert not any(isinstance(n,ast.ImportFrom) for n in ast.walk(parsed))
    assert tuple(inspect.signature(filter_second_round_last_key).parameters)==('observations',)
    batch=BatchOracle(driver)
    records,raw=inputs('model',0,True,False)
    schedule=hashlib.shake_256(b'free-key attacker-only validation').digest(448)
    output=batch.crypt(schedule,2,raw,free=True)
    observations=[(p,q,output[32*i:32*i+16],output[32*i+16:32*i+32]) for i,(p,q) in enumerate(records)]
    result=filter_second_round_last_key(observations);target=struct.unpack('<112I',schedule)[7]
    assert all(((target>>(4*j))&15) in candidates for j,candidates in enumerate(result['nibble_candidates']))
    wrong=batch.crypt(schedule,4,raw,free=True)
    wrong_observations=[(p,q,wrong[32*i:32*i+16],wrong[32*i+16:32*i+32]) for i,(p,q) in enumerate(records)]
    try:filter_second_round_last_key(wrong_observations)
    except ValueError:pass
    else:raise AssertionError('wrong-round fixture was silently force-fit')
    bad=list(observations);bad[0]=(bad[0][0],bad[0][0],bad[0][2],bad[0][3])
    try:filter_second_round_last_key(bad)
    except ValueError:pass
    else:raise AssertionError('invalid chosen-pair precondition accepted')
    return {'status':'passed','attacker_imports_only_math_struct':True,'no_hidden_truth_arguments':True,
            'independent_free_schedule_target_retained':True,'wrong_round_and_invalid_pair_rejected':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--driver',type=Path,required=True)
    print(json.dumps(check(p.parse_args().driver)))
