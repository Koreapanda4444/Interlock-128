"""Inject errors into models, bounds, case inventory and proof-status records."""
import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import zlib
from bootstrap import ROOT,stream,REF


def rejected(function):
    try:function()
    except (AssertionError,ValueError):return
    raise AssertionError('invalid evidence accepted')


def relations():
    from propagation import local_checks
    from walsh import local_checks as linear_checks,hull_control
    from monomial import local_checks as monomial_checks
    from verify import local_algebra_exhaustion
    assert local_checks()['carryless_mutation_detected']
    assert linear_checks()['FM_bijectivity_counterexample_detected']
    assert hull_control()['signed_trail_cancellation']['exact_hull_correlation']==0
    assert monomial_checks()['wrong_XOR_and_nonBoolean_product_mutants_detected']
    assert local_algebra_exhaustion()==131072


def models():
    import words
    from verify import validate,read_records,check_exact_witness
    registration=json.loads((ROOT/'research/phase3/registration/protocol.json').read_text())
    stages=read_records(ROOT/'research/phase3/results');validate(stages,registration)
    bad=copy.deepcopy(stages);bad['differential_word']['data']['round_bounds'][-1]['lower_bound']+=1
    rejected(lambda:validate(bad,registration))
    wrong=copy.deepcopy(stages['differential_paths']['data']['exact_positive_controls'][0]);wrong['assignment']['cost']+=1
    rejected(lambda:check_exact_witness(wrong))
    old=words.UPDATES
    try:
        words.UPDATES=(old[3],old[1],old[2],old[0])
        assert {e:v[0] for e,v in words.graph().items()}!=words.independent_graph()
    finally:words.UPDATES=old
    rejected(lambda:validate({'degree':stages['degree']},registration))


def integrity():
    from verify import read_records,validate,decode_cases
    from confirmation import candidates
    from bootstrap import master
    import hashlib
    stages=read_records(ROOT/'research/phase3/results');r=json.loads((ROOT/'research/phase3/registration/protocol.json').read_text())
    data=copy.deepcopy(stages['subspaces']['data']);cases=decode_cases(data);cases.pop()
    raw=('\n'.join(json.dumps(c,separators=(',',':')) for c in cases)+'\n').encode()
    data.update(cases_jsonl_zlib_base64=base64.b64encode(zlib.compress(raw)).decode(),raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),cases=len(cases))
    altered=copy.deepcopy(stages);altered['subspaces']['data']=data
    rejected(lambda:validate(altered,r))
    ctx=SimpleNamespace(report={'stages':copy.deepcopy(stages)},accept=lambda _:None)
    assert candidates(ctx)['_status']=='not_run_gate_unmet'
    ctx.report['stages']['monomial']['data']['queries'][0]['excluded']=True
    rejected(lambda:candidates(ctx))
    expected=hashlib.shake_256(b'Interlock-128/phase3/v1.0\0control\0'+struct.pack('<5I',20261204,17,3,5,7)).digest(48)
    assert stream('control',17,3,5,7,48)==expected


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=('relations','models','integrity'),required=True)
    args=p.parse_args();globals()[args.mode]();print(json.dumps({'status':'passed','mode':args.mode}))
