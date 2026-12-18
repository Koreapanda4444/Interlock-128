"""Independent finite checks and structural evidence verification."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path
import zlib
from research.common.structure_inputs import ROOT, REF, frozen, digest


def decode_cases(data):
    raw=zlib.decompress(base64.b64decode(data['cases_jsonl_zlib_base64']))
    assert len(raw)==data['raw_bytes'] and hashlib.sha256(raw).hexdigest()==data['raw_sha256']
    return [json.loads(line) for line in raw.decode().splitlines()]


def local_algebra_exhaustion():
    from research.algebraic.degree import DegreeOps
    from research.algebraic.monomials import Monomials, covers
    degree=DegreeOps();mono=Monomials();information={};lookup={}
    for polynomial in range(256):
        terms=[m for m in range(8) if polynomial>>m&1]
        truth=0
        for x in range(8):truth|=(sum((x&m)==m for m in terms)&1)<<x
        lookup[truth]=polynomial
        support=0
        for m in terms:support|=m
        d=max((m.bit_count() for m in terms),default=-1)
        information[polynomial]=(truth,(d,support,0 if polynomial==0 else 1 if polynomial==1 else None),mono.normalize(terms))
    checks=0
    for a,(ta,da,ma) in information.items():
        for b,(tb,db,mb) in information.items():
            for truth,bound,maxima in ((ta^tb,degree.xor(da,db),mono.xor(ma,mb)),(ta&tb,degree.and_(da,db),mono.and_(ma,mb))):
                actual=lookup[truth];expected=information[actual][1]
                assert expected[0]<=bound[0] and expected[1]&~bound[1]==0
                assert all(not(actual>>m&1) or covers(maxima,m) for m in range(8));checks+=1
    return checks


def check_linear_assignment(value):
    w=value['assignment'];states=w['mask_states'];layers=w['FS_LAT_masks'];cost=0
    def trans(mask):
        return sum(((mask&REF.linear(1<<i)).bit_count()&1)<<i for i in range(32))
    def s_relation(u,v):
        nonlocal cost
        for n in range(8):
            a=u>>(4*n)&15;b=v>>(4*n)&15
            coefficient=sum(1-2*(((a&x)^(b&REF.SBOX[x])).bit_count()&1) for x in range(16))
            assert coefficient;cost+=bool(a)
    for r,(initial,final) in enumerate(zip(states,states[1:])):
        a,b,c,d=initial
        aa,bb,cc,dd=REF.ror(final[1],13),REF.ror(final[3],27),REF.ror(final[0],5),REF.ror(final[2],21)
        q1,v1=layers[2*r];q4,v4=layers[2*r+1]
        assert q1==b^bb and q4==a^aa and v1==trans(a) and v4==trans(dd)
        assert c or (d==dd)
        assert bb or (c==cc)
        assert any(initial) and any(final)
        s_relation(q1,v1);s_relation(q4,v4)
    assert cost==w['cost'] and cost<value['threshold']


def check_differential_assignment(value):
    w=value['assignment'];states=w['states'];layers=iter(w['S_layers']);fm=iter(w['FM_shared_y_pairs_keys']);cost=0
    def substitution(expected):
        nonlocal cost
        a,b=next(layers);assert a==expected
        for n in range(8):
            dx=a>>(4*n)&15;dy=b>>(4*n)&15
            assert any(REF.SBOX[x]^REF.SBOX[x^dx]==dy for x in range(16));cost+=bool(dx)
        return b
    def fs(delta):return REF.linear(substitution(delta))
    def mixed(delta):
        dy=substitution(delta);y,yp,key=next(fm);assert y^yp==dy
        def calc(x):
            u=(x+REF.rol(key,9))&REF.MASK;v=REF.rol(x^key,7)
            return REF.rol((u+v)&REF.MASK,11)^REF.rol(x&REF.rol(key,3),19)
        return REF.linear(substitution(calc(y)^calc(yp)))
    for initial,final in zip(states,states[1:]):
        a,b,c,d=initial;a^=fs(b);c^=mixed(d);b^=mixed(c);d^=fs(a)
        assert list(final)==[REF.rol(c,5),REF.rol(a,13),REF.rol(d,21),REF.rol(b,27)]
    assert cost==w['cost'] and cost<value['threshold']


def check_exact_witness(record):
    from research.algebraic.boolean_circuit import Circuit, Bits, bits, integer
    w=record['assignment'];key=bytes.fromhex(w['master_key']);schedule=REF.round_keys(key)
    class Recorder(Circuit):
        def __init__(self):super().__init__(Bits());self.inputs=[]
        def sub(self,word):
            self.inputs.append(integer(word));return super().sub(word)
    traces=[]
    for which in ('left','right'):
        circuit=Recorder();state=tuple(bits(x) for x in w[which])
        for row in schedule[:record['rounds']]:state=circuit.forward(state,tuple(bits(x) for x in row))
        assert [integer(x) for x in state]==w[which+'_output'];traces.append(circuit.inputs)
    cost=sum(bool((a^b)>>(4*n)&15) for a,b in zip(*traces) for n in range(8))
    assert cost==w['cost'] and cost<record['threshold']


def validate(stages,registration,profile='full'):
    from research.common.structure_runtime import STAGES
    from research.structural.word_bounds import graph, independent_graph, bounds
    from research.algebraic.degree import degree_bounds
    from research.algebraic.monomials import covers
    needed=set(STAGES)-{'verification'}
    assert needed.issubset(stages),'partial stage inventory cannot certify full campaign'
    for family in ('differential','linear'):
        expected=independent_graph(family);actual={edge:v[0] for edge,v in graph(family).items()}
        assert expected==actual
        calculated=bounds({edge:(v,) for edge,v in expected.items()})
        recorded=stages[family+'_word']['data']
        assert [r['lower_bound'] for r in recorded['round_bounds']]==[r['lower_bound'] for r in calculated['round_bounds']]
        assert len(recorded['round_bounds'])==28
        queries=stages[family+'_bits']['data']['optimized_bounds']
        assert [q['rounds'] for q in queries]==([2] if profile=='smoke' else registration['threshold_rounds'])
        for q in stages[family+'_bits']['data']['optimized_bounds']:
            lower=recorded['round_bounds'][q['rounds']-1]['lower_bound']
            assert q['threshold']==lower+1 and q['lower_bound']==lower+int(q['result']=='unsat')
            assert q['actual_upper_bound'] is None
            assert q['result'] in ('sat','unsat','unknown','timeout')
            if q['result']=='unsat':assert q['bound_evidence']=='solver_conditional' and not q['externally_checked']
            if q['result']=='sat':
                (check_linear_assignment if family=='linear' else check_differential_assignment)(q)
    current=degree_bounds();stored=stages['degree']['data']['directions']
    for direction in current:
        assert json.loads(json.dumps(stored[direction]))==json.loads(json.dumps(current[direction]))
    data=stages['subspaces']['data'];cases=decode_cases(data)
    structures=registration['structures']
    rounds=registration['exact_rounds']
    if profile=='smoke':structures=[s for s in structures if s['id'] in ('d4-s0','d4-s4')];rounds=[1,28]
    expected={(s['id'],k,b,r) for s in structures for k in (s['keys'] if profile=='full' else [0]) for b in (s['bases'] if profile=='full' else [0]) for r in rounds}
    found=set();total=0
    for case in cases:
        identity=(case['structure'],case['key_index'],case['base_index'],case['rounds'])
        assert identity in expected and identity not in found;found.add(identity)
        assert case['blocks']==1<<case['dimension'];total+=case['blocks']
        assert len(case['coordinate_degrees'])==len(case['highest_monomials'])==128
        for d,m in zip(case['coordinate_degrees'],case['highest_monomials']):
            assert (d==-1 and m is None) or (m is not None and m.bit_count()==d and m<(1<<case['dimension']))
        assert case['XOR_sum_hex']==case['full_cube_coefficient_hex']
        assert all(d<=u for d,u in zip(case['coordinate_degrees'],stored['forward'][case['rounds']]['coordinate_upper_bounds']))
    assert found==expected and len(cases)==data['cases'] and total==data['encrypted_blocks']
    if profile=='full':assert len(cases)==2000 and total==8038400
    for q in stages['monomial']['data']['queries']:
        assert q['excluded']==(not covers(q['maximal_masks'],q['full_cube_mask']))
    assert stages['monomial']['data']['certified_integral_candidates']==[q for q in stages['monomial']['data']['queries'] if q['excluded']]
    for q in stages['joins']['data']['queries']:assert q['disjoint']==not_intersection(q['forward_middle'],q['backward_middle'])
    for q in stages['differential_paths']['data']['exact_positive_controls']:
        assert q['result']=='sat';check_exact_witness(q)
    exact=stages['differential_paths']['data']['exact_optimization']
    assert [q['rounds'] for q in exact]==([1] if profile=='smoke' else [1,2])
    for q in exact:
        if q['result']=='sat':check_exact_witness(q)
    return {'verified_stages':len(needed),'exact_case_inventory':len(cases),'block_inventory':total,
        'independent_DP_and_bit_assignments':True,'exact_witness_cost_via_Boolean_circuit':True,
        'external_UNSAT_proof_checker':False}


def not_intersection(a,b):return not(set(a)&set(b))


def read_records(folder):
    from research.common.structure_runtime import STAGES
    values={}
    for name in STAGES:
        if name=='verification':continue
        values[name]=json.loads(_relocate(folder / (name + '.json')).read_text())
    manifest=folder/'manifest.json'
    if _relocate(manifest).exists():
        index=json.loads(_relocate(manifest).read_text())
        assert digest(json.loads(_relocate(ROOT / 'research/phase3/registration/protocol.json').read_text()))==index['registration_sha256']
        for name,h in index['result_sha256'].items():
            assert hashlib.sha256(_relocate(folder / name).read_bytes()).hexdigest()==h,'recorded evidence bytes changed'
    return values


def run(ctx):
    source=ctx.report['stages']
    if not (set(source)>={'foundation','degree','subspaces'}):source=read_records(ROOT/'research/phase3/results')
    result=validate(source,ctx.registration,ctx.profile)
    result['local_polynomial_operator_cases']=local_algebra_exhaustion()
    result['frozen']=frozen();ctx.accept('independent-structural-evidence-verification')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--records',type=Path,default=_REPO_ROOT/'research/phase3/results');args=p.parse_args()
    registration=json.loads(_relocate(ROOT / 'research/phase3/registration/protocol.json').read_text())
    result=validate(read_records(args.records),registration)
    result['local_polynomial_operator_cases']=local_algebra_exhaustion();result['frozen']=frozen()
    print(json.dumps(result))
