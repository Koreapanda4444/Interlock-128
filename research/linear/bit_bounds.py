"""Exact FS LAT support and XOR-mask joins; explicitly opaque FM relation."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import z3
from research.differential.bit_bounds import BV
from research.linear.hulls import walsh
from research.common.structure_inputs import REF


class Model:
    def __init__(self,rounds):
        self.solver=z3.Solver();self.serial=0;self.activity=[];self.layers=[]
        self.states=[tuple(self.fresh() for _ in range(4))];self.nonzero(self.states[0])
        lat=walsh(REF.SBOX)
        for r in range(rounds):
            state=list(self.states[-1])
            for target,source,kind in ((0,1,'FS'),(2,3,'FM'),(1,2,'FM'),(3,0,'FS')):
                contribution=self.fresh();target_mask=state[target]
                if kind=='FM':
                    self.solver.add(z3.Implies(target_mask==0,contribution==0))
                else:
                    v=target_mask^z3.RotateRight(target_mask,3)^z3.RotateRight(target_mask,17)
                    for n in range(8):
                        x=z3.Extract(4*n+3,4*n,contribution);y=z3.Extract(4*n+3,4*n,v)
                        self.solver.add(z3.Or(*(z3.And(x==a,z3.Or(*(y==b for b in range(16) if lat[a][b]))) for a in range(16))))
                        self.activity.append(x!=0)
                    self.layers.append((contribution,v))
                state[source]^=contribution;self.nonzero(state)
            output=tuple(self.fresh() for _ in range(4))
            for a,b,n in zip(output,(state[2],state[0],state[3],state[1]),(5,13,21,27)):
                self.solver.add(a==z3.RotateLeft(b,n))
            self.states.append(output)
    def fresh(self):
        self.serial+=1;return z3.BitVec(f'mask_{self.serial}',32)
    def nonzero(self,state):self.solver.add(z3.Or(*(x!=0 for x in state)))
    def witness(self,assignment):
        read=lambda x:assignment.eval(x,model_completion=True).as_long()
        return {'mask_states':[[read(x) for x in state] for state in self.states],
                'FS_LAT_masks':[[read(a),read(b)] for a,b in self.layers],
                'cost':sum(z3.is_true(assignment.eval(x,model_completion=True)) for x in self.activity),
                'kind':'relaxed mask trail; FM Walsh values/signs are unconstrained, not an actual trail upper bound'}


def run(ctx):
    from research.structural.query_records import query
    from research.structural.word_bounds import bounds, graph
    word={row['rounds']:row['lower_bound'] for row in bounds(graph('linear'))['round_bounds']}
    records=[]
    for rounds in ([2] if ctx.profile=='smoke' else ctx.registration['threshold_rounds']):
        value=query(ctx,'linear',rounds,word[rounds]+1)
        value.update(verified_word_lower_bound=word[rounds],
            lower_bound=word[rounds]+int(value['result']=='unsat'),
            bound_evidence='solver_conditional' if value['result']=='unsat' else 'verified_bound (word only)')
        records.append(value)
    ctx.accept('linear-bit-LAT-thresholds')
    return {'evidence':'mixed: sound relaxation, solver-conditional exclusions only',
            'key_model':'all fixed round schedules; no independent-key averaging',
            'FM_relation':'opaque C_F(u,v), only v=0 forces u=0; cost0, no FM bijectivity assumption',
            'FS_relation':'nonzero signed LAT entries after L transpose; key XOR contributes sign, not support',
            'mask_fanout':'source masks combine by XOR in exact sequential state',
            'normalized_correlations_or_hulls_computed':False,'optimized_bounds':records}
