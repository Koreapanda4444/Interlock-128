"""DDT projection with exact shared-value FM carry and key relations."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import itertools
import z3
from research.common.structure_inputs import REF, load

BV=load('p3_frozen_bitvectors','research/structural/bitvectors.py')


def ddt():
    return [[sum((REF.SBOX[x]^REF.SBOX[x^a])==b for x in range(16)) for b in range(16)] for a in range(16)]


class Model:
    def __init__(self,rounds):
        self.solver=z3.Solver();self.serial=0;self.activity=[];self.layers=[];self.fm_values=[]
        self.states=[tuple(self.fresh('delta') for _ in range(4))]
        self.solver.add(z3.Or(*(x!=0 for x in self.states[0])))
        for r in range(rounds):
            a,b,c,d=self.states[-1]
            a=a^self.fs(b);self.nonzero(a,b,c,d)
            c=c^self.fm(d);self.nonzero(a,b,c,d)
            b=b^self.fm(c);self.nonzero(a,b,c,d)
            d=d^self.fs(a);self.nonzero(a,b,c,d)
            state=tuple(self.fresh('state') for _ in range(4))
            for x,y in zip(state,(z3.RotateLeft(c,5),z3.RotateLeft(a,13),z3.RotateLeft(d,21),z3.RotateLeft(b,27))):self.solver.add(x==y)
            self.states.append(state)
    def fresh(self,label):
        self.serial+=1;return z3.BitVec(f'{label}_{self.serial}',32)
    def nonzero(self,*state):self.solver.add(z3.Or(*(x!=0 for x in state)))
    def substitution(self,delta):
        output=self.fresh('s_delta');table=ddt()
        for n in range(8):
            x=z3.Extract(4*n+3,4*n,delta);y=z3.Extract(4*n+3,4*n,output)
            self.solver.add(z3.Or(*(z3.And(x==a,z3.Or(*(y==b for b in range(16) if table[a][b]))) for a in range(16))))
            self.activity.append(x!=0)
        self.layers.append((delta,output));return output
    def fs(self,delta):return BV.linear(self.substitution(delta))
    def fm(self,delta):
        dy=self.substitution(delta);y=self.fresh('y');yp=self.fresh('yp');key=self.fresh('key')
        self.solver.add(y^yp==dy)
        def mixed(value):
            u=value+z3.RotateLeft(key,9)
            v=z3.RotateLeft(value^key,7)
            return z3.RotateLeft(u+v,11)^z3.RotateLeft(value&z3.RotateLeft(key,3),19)
        dw=mixed(y)^mixed(yp)
        self.fm_values.append((y,yp,key))
        return BV.linear(self.substitution(dw))
    def witness(self,assignment):
        read=lambda x:assignment.eval(x,model_completion=True).as_long()
        return {'states':[[read(x) for x in row] for row in self.states],
                'S_layers':[[read(x),read(y)] for x,y in self.layers],
                'FM_shared_y_pairs_keys':[[read(x) for x in row] for row in self.fm_values],
                'cost':sum(z3.is_true(assignment.eval(x,model_completion=True)) for x in self.activity),
                'kind':'relaxed assignment; not a concrete plaintext/key witness'}


def local_checks():
    table=ddt();checks=0
    for x,xp in itertools.product(range(16),repeat=2):
        assert table[x^xp][REF.SBOX[x]^REF.SBOX[xp]]>0;checks+=1
    # Independent bit-carry construction exhausts every pair of 4-bit operands.
    mutation_detected=False
    for u,v in itertools.product(range(16),repeat=2):
        carry=0;out=0
        for bit in range(4):
            a=u>>bit&1;b=v>>bit&1;out|=(a^b^carry)<<bit
            carry=(a&b)^(a&carry)^(b&carry)
        assert out==(u+v)&15;checks+=1
        mutation_detected|=((u^v)!=((u+v)&15))
        for yp in range(16):
            for key in range(16):
                assert ((u&key)^(yp&key))==((u^yp)&key);checks+=1
    assert mutation_detected
    # These are algebraic identities, rather than a random-sample soundness claim.
    return {'exhaustive_cases':checks,'carryless_mutation_detected':mutation_detected,
            'DDT_relation_exact_by_256_input_pairs':True,
            'proof_direction':'actual S pair implies DDT; actual shared y/key satisfies exact FM additions and AND; forgetting S value consistency only adds assignments',
            'shared_key_AND_proof':'(y&K) XOR (yp&K) = (y XOR yp)&K',
            'rotation_order':'same left rotations5/13/21/27 and ordered a,c,b,d as frozen value model',
            'random_tests_prove_soundness':False}


def run(ctx):
    checks=local_checks();ctx.accept('differential-bit-local-implications')
    result={'evidence':'exact_math','local_checks':checks,'key_model':'all free same-key round schedules',
            'relaxation':'DDT projection drops S input/output value consistency; FM shared y and key, carries and AND preserved',
            'optimized_bounds':[], 'no_probability_product':True}
    from research.structural.word_bounds import bounds, graph
    from research.structural.query_records import query
    word={r['rounds']:r['lower_bound'] for r in bounds(graph())['round_bounds']}
    rounds=[2] if ctx.profile=='smoke' else ctx.registration['threshold_rounds']
    for r in rounds:
        record=query(ctx,'differential',r,word[r]+1)
        record['verified_word_lower_bound']=word[r]
        record['lower_bound']=word[r]+int(record['result']=='unsat')
        record['bound_evidence']='solver_conditional' if record['result']=='unsat' else 'verified_bound (word only)'
        result['optimized_bounds'].append(record)
    result['evidence']='mixed: exact_math local relations; verified word bound; solver_conditional UNSAT only'
    return result
