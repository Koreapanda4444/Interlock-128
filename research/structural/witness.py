"""Replay solver outputs in C and independent Python before accepting a claim."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import copy
import hashlib
from pathlib import Path
import struct
import sys
from research.common.exact_runtime import master_key, plain_blocks

ROOT=_REPO_ROOT

from tests import reference as reference


def words(data):return list(struct.unpack('<4I',data))

def block(values):
    if len(values)!=4 or any(type(x)!=int or not 0<=x<2**32 for x in values):raise ValueError('invalid witness word')
    return struct.pack('<4I',*values)

def replay(w,oracle):
    rounds=w['rounds'];schedule=w['schedule']
    if not 0<=rounds<=28 or len(schedule)!=28 or any(len(row)!=4 for row in schedule):raise ValueError('invalid witness dimensions')
    raw=b''.join(block(row) for row in schedule)
    p,q=block(w['plaintext']),block(w['paired_plaintext'])
    if [a^b for a,b in zip(w['plaintext'],w['paired_plaintext'])]!=w['input_difference']:
        raise AssertionError('witness input relation mismatch')
    outputs=block(w['left_output'])+block(w['right_output'])
    if oracle.crypt(raw,rounds,p+q,free=True)!=outputs:raise AssertionError('C free-key witness replay mismatch')
    independent=b''.join(reference.encrypt_prefix(x,schedule,rounds) for x in (p,q))
    if independent!=outputs:raise AssertionError('independent Python witness replay mismatch')
    actual=False
    if w['key_model']=='fixed_master':
        key=bytes.fromhex(w['master_key'])
        if [list(row) for row in reference.round_keys(key)]!=schedule:raise AssertionError('master schedule mismatch')
        if oracle.crypt(key,rounds,p+q)!=outputs:raise AssertionError('actual master-key C witness mismatch')
        actual=True
    elif w['key_model']!='free_subkeys':raise ValueError('unknown key model')
    return {'replayed_C':True,'replayed_independent_Python':True,'actual_SHAKE_master_realized':actual,
            'witness_bytes_sha256':hashlib.sha256(raw+p+q+outputs).hexdigest()}


def make_witness(rounds,schedule,plain,left,right,model='free_subkeys',key=None):
    p=words(plain);q=p.copy();q[0]^=1
    return {'rounds':rounds,'key_model':model,'master_key':key.hex() if key is not None else None,
            'schedule':[list(row) for row in schedule],'plaintext':p,'paired_plaintext':q,
            'input_difference':[1,0,0,0],'left_output':list(left),'right_output':list(right)}


def cross_validate(ctx):
    import z3
    from research.structural import bitvectors as model
    fixtures=[];bad_rejected=0
    for index in (0,1):
        key=master_key(index);schedule=reference.round_keys(key)
        for rounds in (1,2,3,4,8):
            plain=plain_blocks('model',rounds,700,index,1)
            p=words(plain);q=p.copy();q[0]^=1
            keys=model.keys_for(rounds,key)
            left=model.evaluate(model.encrypt(tuple(map(model.constant,p)),keys))
            right=model.evaluate(model.encrypt(tuple(map(model.constant,q)),keys))
            witness=make_witness(rounds,schedule,plain,left,right,'fixed_master',key)
            fixtures.append(replay(witness,ctx.oracle))
            bad=copy.deepcopy(witness);bad['left_output'][0]^=1
            try:replay(bad,ctx.oracle)
            except AssertionError:bad_rejected+=1
            else:raise AssertionError('corrupt output accepted')
    # A deliberately incorrect simultaneous update uses old c in the b update.
    key=master_key(4);plain=plain_blocks('model',1,701,4,1)
    state=tuple(map(model.constant,words(plain)));keys=model.keys_for(1,key)[0]
    a,b,c,d=state
    wrong_a=a^model.fs(b,keys[0]);wrong_c=c^model.fm(d,keys[1]);wrong_b=b^model.fm(c,keys[2]);wrong_d=d^model.fs(wrong_a,keys[3])
    wrong=model.evaluate((z3.RotateLeft(wrong_c,5),z3.RotateLeft(wrong_a,13),z3.RotateLeft(wrong_d,21),z3.RotateLeft(wrong_b,27)))
    correct=ctx.oracle.crypt(key,1,plain)
    if block(wrong)==correct:raise AssertionError('mutation fixture accidentally equal')
    # Free schedules are not labelled as master-key-realizable.
    raw=hashlib.shake_256(b'phase2 independent free witness').digest(448);values=struct.unpack('<112I',raw)
    schedule=[values[4*r:4*r+4] for r in range(28)];plain=bytes(16);q=bytes([1])+bytes(15)
    output=ctx.oracle.crypt(raw,3,plain+q,free=True)
    free=make_witness(3,schedule,plain,words(output[:16]),words(output[16:]))
    result=replay(free,ctx.oracle)
    if result['actual_SHAKE_master_realized']:raise AssertionError('free schedule incorrectly certified')
    # Grounded SAT and UNSAT are validation controls, not search discoveries.
    if ctx.solver_count+2>64:raise ValueError('solver query cap')
    key=master_key(0);plain=plain_blocks('model',1,702,0,1)
    p,ks,left,right=model.paired(1,[1,0,0,0],key)
    solver=z3.Solver();solver.set(timeout=1000)
    solver.add(*(a==model.constant(v) for a,v in zip(p,words(plain))))
    ctx.solver_count+=1
    if solver.check()!=z3.sat:raise AssertionError('grounded SAT control did not solve')
    assignment=solver.model()
    fixture=make_witness(1,reference.round_keys(key),plain,
        [assignment.eval(v).as_long() for v in left],[assignment.eval(v).as_long() for v in right],'fixed_master',key)
    grounded=replay(fixture,ctx.oracle)
    solver.add(left[0]!=model.constant(fixture['left_output'][0]));ctx.solver_count+=1
    if solver.check()!=z3.unsat:raise AssertionError('grounded wrong-output constraint not UNSAT')
    ctx.accept('witness-replay-controls')
    return {'C_and_Python_replayed':len(fixtures)+2,'grounded_SAT_witness':fixture,'grounded_SAT_replay':grounded,'wrong_output_UNSAT_control':True,'corrupted_outputs_rejected':bad_rejected,
            'wrong_sequential_update_detected':True,'free_key_realizability_not_assumed':True,
            'scope':'these controls validate replay and catch injected errors; solver SAT results are added by the bounded-query stage'}
