"""Independent scalar predicates and truthful missing-full-round classification."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import hashlib
import json
import numpy as np
from types import SimpleNamespace
from research.differential.discovery import counts
from research.differential.events import events
from research.structural.independent_gate import independent_full, scalar_count
from research.linear.discovery import agreements, masks


def check():
    raw=hashlib.shake_256(b'independent full-round predicate control').digest(64*16)
    paired=np.frombuffer(raw,dtype=np.uint8).reshape(32,2,16)
    delta=paired[:,0]^paired[:,1]
    expected=counts(delta)
    for event,count in zip(events(),expected):
        assert scalar_count('differential',{'event':event},bytes(len(raw)),raw)==int(count)
    plain=hashlib.shake_256(b'independent scalar linear control').digest(len(raw))
    for definition in masks()[::7]:
        assert scalar_count('linear',{'mask':definition},plain,raw)==int(agreements(plain,raw,[definition])[0])
    ctx=SimpleNamespace(load=lambda name:{'full_round_hypotheses_executed':0})
    result=independent_full(ctx)
    assert result['_status']=='not_run_gate_unmet' and result['independent_full_round_tests_executed']==0
    return {'status':'passed','scalar_differential_events':166,'scalar_linear_masks':55,'no_candidate_not_counted_as_negative':True}

if __name__=='__main__':print(json.dumps(check()))
