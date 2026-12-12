"""Sound word-support relations; concrete paths and abstract paths are distinct."""
import itertools
from bootstrap import REF

UPDATES = ((0,1,'FS'),(2,3,'FM'),(1,2,'FM'),(3,0,'FS'))


def support(values):
    return sum(bool(v)<<i for i,v in enumerate(values))


def xor_support(a,b):
    return (a|b,) if not a or not b else (0,1)


def graph():
    edges = {}
    for start in range(1,16):
        frontier=[([start>>i&1 for i in range(4)],[],[start])]
        for target,source,kind in UPDATES:
            new=[]
            for state,costs,path in frontier:
                input_active=state[source]
                outputs=(input_active,) if kind=='FS' or not input_active else (0,1)
                for output in outputs:
                    for changed in xor_support(state[target],output):
                        after=state.copy();after[target]=changed
                        if support(after):new.append((after,costs+[input_active],path+[support(after)]))
            frontier=new
        for state,parts,path in frontier:
            end=support([state[2],state[0],state[3],state[1]])
            value=(sum(parts),tuple(parts),tuple(path))
            if (start,end) not in edges or value<edges[start,end]:edges[start,end]=value
    return edges


def independent_graph():
    """Exhaust every two-bit word value and allowed local difference value."""
    edges={}
    for initial in itertools.product(range(4),repeat=4):
        if not any(initial):continue
        states=[(initial,0)]
        for target,source,kind in UPDATES:
            new=[]
            for state,cost in states:
                possibilities=(0,) if not state[source] else range(1,4) if kind=='FS' else range(4)
                for delta in possibilities:
                    after=list(state);after[target]^=delta
                    assert any(after)
                    new.append((tuple(after),cost+bool(state[source])))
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
