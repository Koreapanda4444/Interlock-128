"""Positive synthetic gate controls are never treated as cipher evidence."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import copy
import json
from research.structural.full_round_gate import LEGACY_MASK, qualifies


def check():
    candidate={'rounds':8,'difference':{'words':[1,0,0,0]},'event':{'kind':'masked_zero','mask_hex':f'{LEGACY_MASK:032x}'}}
    state={'full_round_statistical_gate_met':True}
    proof={'result':'unsat','query':{'id':'synthetic-gate-only','rounds':8,'key_model':'free_subkeys','input_difference':[1,0,0,0]}}
    assert qualifies(candidate,'differential',state,[proof])['eligible']
    pinned=copy.deepcopy(proof);pinned['query']['pinned_plaintext']=[0]*4
    assert not qualifies(candidate,'differential',state,[pinned])['eligible']
    sat=copy.deepcopy(proof);sat['result']='sat'
    assert not qualifies(candidate,'differential',state,[sat])['eligible']
    assert not qualifies(candidate,'differential',{'full_round_statistical_gate_met':False},[proof])['eligible']
    assert not qualifies(candidate,'linear',state,[proof])['eligible']
    lower=copy.deepcopy(candidate);lower['rounds']=2
    assert not qualifies(lower,'differential',state,[proof])['eligible']
    return {'status':'passed','synthetic_positive_gate':True,'unpinned_structural_evidence_required':True,'low_round_not_extended':True}

if __name__=='__main__':print(json.dumps(check()))
