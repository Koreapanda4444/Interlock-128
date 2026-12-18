"""Sound word-support relations; concrete paths and abstract paths are distinct."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import itertools
from research.common.structure_inputs import REF

UPDATES = ((0,1,'FS'),(2,3,'FM'),(1,2,'FM'),(3,0,'FS'))


def support(values):
    return sum(bool(v)<<i for i,v in enumerate(values))


def xor_support(a,b):
    return (a|b,) if not a or not b else (0,1)


def graph(mode="differential"):
    edges = {}
    for start in range(1,16):
        frontier=[([start>>i&1 for i in range(4)],[],[start])]
        for target,source,kind in UPDATES:
            if mode=="linear":target,source=source,target
            new=[]
            for state,costs,path in frontier:
                input_active=state[source]
                outputs=(input_active,) if kind=='FS' or not input_active else (0,1)
                for output in outputs:
                    for changed in xor_support(state[target],output):
                        after=state.copy();after[target]=changed
                        if support(after):new.append((after,costs+[input_active if mode=="differential" or kind=="FS" else 0],path+[support(after)]))
            frontier=new
        for state,parts,path in frontier:
            end=support([state[2],state[0],state[3],state[1]])
            value=(sum(parts),tuple(parts),tuple(path))
            if (start,end) not in edges or value<edges[start,end]:edges[start,end]=value
    return edges


def independent_graph(mode="differential"):
    """Exhaust every two-bit word value and allowed local difference value."""
    edges={}
    for initial in itertools.product(range(4),repeat=4):
        if not any(initial):continue
        states=[(initial,0)]
        # Independent of the mutable model's UPDATES constant.
        for target,source,kind in ((0,1,'FS'),(2,3,'FM'),(1,2,'FM'),(3,0,'FS')):
            if mode=="linear":target,source=source,target
            new=[]
            for state,cost in states:
                possibilities=(0,) if not state[source] else range(1,4) if kind=='FS' else range(4)
                for delta in possibilities:
                    after=list(state);after[target]^=delta
                    assert any(after)
                    new.append((tuple(after),cost+bool(state[source])*(mode=="differential" or kind=="FS")))
            states=new
        for state,cost in states:
            identity=(support(initial),support([state[2],state[0],state[3],state[1]]))
            edges[identity]=min(edges.get(identity,10**9),cost)
    return edges


def verify_differential_graph():
    actual={edge:value[0] for edge,value in graph().items()}
    assert actual==independent_graph()
    pivots={}
    for bit in range(32):
        row=REF.linear(1<<bit)
        while row:
            pivot=row.bit_length()-1
            if pivot in pivots:row^=pivots[pivot]
            else:pivots[pivot]=row;break
    assert len(pivots)==32 and len(set(REF.SBOX))==16
    return {'edges':len(actual),'states':15,'independent_two_bit_relation_exhausted':True,'L32_rank':32}


def differential(ctx):
    checks=verify_differential_graph()
    rows=[{'input':a,'output':b,'cost':v[0],'first_S_costs':v[1],'micro_supports':v[2],
           'FM_second_layer_cost':0} for (a,b),v in sorted(graph().items())]
    ctx.accept('differential-word-transition-system')
    result={'evidence':'verified_bound','checks':checks,'transitions':rows,
        'cost_definition':'one minimum active nibble per active first S-layer in FS/FM; FM second S-layer lower cost0',
        'soundness':'FS is injective (S permutation,L rank32); FM0->0,nonzero->0/nonzero; exact XOR support; each shear is a block permutation; shared-word constraints relaxed',
        'key_model':'all fixed same-key schedules, including actual SHAKE schedules',
        'abstract_witness_is_actual_trace':False}
    if 'bounds' in globals():result.update(bounds(graph()))
    return result


def bounds(edges):
    infinity=10**6
    distances={state:0 for state in range(1,16)};paths={state:[state] for state in distances}
    rows=[];certificate=[list(distances.values())]
    for rounds in range(1,29):
        next_cost={state:infinity for state in distances};next_paths={}
        for (a,b),edge in sorted(edges.items()):
            value=distances[a]+edge[0];path=paths[a]+[b]
            if value<next_cost[b] or (value==next_cost[b] and path<next_paths[b]):
                next_cost[b]=value;next_paths[b]=path
        distances,paths=next_cost,next_paths
        best=min(distances,key=lambda s:(distances[s],paths[s]))
        rows.append({'rounds':rounds,'lower_bound':distances[best],
                     'abstract_optimum':distances[best],'abstract_path':paths[best],
                     'actual_upper_bound':None})
        certificate.append([distances[s] for s in range(1,16)])
    # Independent tropical matrix powers, including all start/end states.
    matrix=[[edges.get((i,j),(infinity,))[0] for j in range(1,16)] for i in range(1,16)]
    def multiply(a,b):
        return [[min(a[i][k]+b[k][j] for k in range(15)) for j in range(15)] for i in range(15)]
    def power(n):
        result=[[0 if i==j else infinity for j in range(15)] for i in range(15)];base=matrix
        while n:
            if n&1:result=multiply(result,base)
            n//=2
            if n:base=multiply(base,base)
        return result
    for row in rows:
        assert min(map(min,power(row['rounds'])))==row['abstract_optimum']
        assert sum(edges[a,b][0] for a,b in zip(row['abstract_path'],row['abstract_path'][1:]))==row['abstract_optimum']
    return {'round_bounds':rows,'bellman_distances':certificate,
            'independent_min_plus_matrix_power_verified':True,
            'prefix_and_arbitrary_segment':'round structure identical; bound holds on any consecutive segment with a common schedule; actual segment keys need not be independent'}


def linear(ctx):
    edges=graph('linear')
    assert {edge:value[0] for edge,value in edges.items()}==independent_graph('linear')
    ctx.accept('linear-word-transition-and-all-round-bounds')
    return {'evidence':'verified_bound','key_model':'every fixed same-key schedule',
        'cost_definition':'FS active LAT input nibbles only; no unproved FM nonlinear activity charged',
        'soundness':'target mask preserved across XOR shear; source masks XOR with function input mask; FS nonzero target implies nonzero input contribution; FM may have zero contribution',
        'independent_two_bit_relation_exhausted':True,
        'transitions':[{'input':a,'output':b,'cost':v[0],'micro_supports':v[2]} for (a,b),v in sorted(edges.items())],
        **bounds(edges)}
