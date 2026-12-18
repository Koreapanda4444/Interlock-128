"""Replay concrete traces; compare local weights with finite actual probabilities."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import collections
import math
import struct
import z3
from research.common.structure_inputs import REF, master, stream
from research.differential.bit_bounds import BV, ddt


def intermediate(value,key):
    y=REF.substitute(value^key);u=(y+REF.rol(key,9))&REF.MASK
    v=REF.rol(y^key,7)
    return REF.rol((u+v)&REF.MASK,11)^REF.rol(y&REF.rol(key,3),19)


def trace(left,right,schedule,rounds):
    rows=[];cost=0;weight=0;table=ddt()
    for r in range(rounds):
        a=list(left);b=list(right);layers=[]
        for target,source,kind,index in ((0,1,'FS',0),(2,3,'FM',1),(1,2,'FM',2),(3,0,'FS',3)):
            k=schedule[r][index];inputs=[(a[source]^k,b[source]^k)]
            if kind=='FM':inputs.append((intermediate(a[source],k)^REF.rol(k,13),intermediate(b[source],k)^REF.rol(k,13)))
            for x,xp in inputs:
                dx=x^xp;dy=REF.substitute(x)^REF.substitute(xp)
                layers.append([dx,dy])
                for n in range(8):
                    d=(dx>>(4*n))&15;e=(dy>>(4*n))&15
                    assert table[d][e]
                    cost+=bool(d);weight-=math.log2(table[d][e]/16)
            f=REF.fs if kind=='FS' else REF.fm
            a[target]^=f(a[source],k);b[target]^=f(b[source],k)
        left=(REF.rol(a[2],5),REF.rol(a[0],13),REF.rol(a[3],21),REF.rol(a[1],27))
        right=(REF.rol(b[2],5),REF.rol(b[0],13),REF.rol(b[3],21),REF.rol(b[1],27))
        rows.append({'rounds':r+1,'cost':cost,'delta':[x^y for x,y in zip(left,right)],'S_layers':layers})
    return left,right,rows,weight


class ExactModel:
    def __init__(self,rounds):
        self.solver=z3.Solver();self.activity=[];self.master=master(0)
        self.left=tuple(z3.BitVec(f'p{i}',32) for i in range(4))
        self.right=tuple(z3.BitVec(f'q{i}',32) for i in range(4))
        self.solver.add(z3.Or(*(a!=b for a,b in zip(self.left,self.right))))
        l=self.left;r=self.right
        def track(delta):
            self.activity.extend(z3.Extract(4*n+3,4*n,delta)!=0 for n in range(8))
        for key in BV.keys_for(rounds,self.master):
            a=list(l);b=list(r)
            for target,source,kind,j in ((0,1,'FS',0),(2,3,'FM',1),(1,2,'FM',2),(3,0,'FS',3)):
                track(a[source]^b[source])
                if kind=='FM':
                    def w(x):
                        y=BV.substitute(x^key[j]);u=y+z3.RotateLeft(key[j],9);v=z3.RotateLeft(y^key[j],7)
                        return z3.RotateLeft(u+v,11)^z3.RotateLeft(y&z3.RotateLeft(key[j],3),19)
                    track(w(a[source])^w(b[source]))
                f=BV.fs if kind=='FS' else BV.fm
                a[target]^=f(a[source],key[j]);b[target]^=f(b[source],key[j])
            l=tuple(z3.RotateLeft(x,n) for x,n in zip((a[2],a[0],a[3],a[1]),(5,13,21,27)))
            r=tuple(z3.RotateLeft(x,n) for x,n in zip((b[2],b[0],b[3],b[1]),(5,13,21,27)))
        self.outputs=(l,r)
    def witness(self,assignment):
        read=lambda values:[assignment.eval(x,model_completion=True).as_long() for x in values]
        return {'left':read(self.left),'right':read(self.right),'left_output':read(self.outputs[0]),
                'right_output':read(self.outputs[1]),'master_key':self.master.hex(),
                'cost':sum(z3.is_true(assignment.eval(x,model_completion=True)) for x in self.activity),
                'kind':'concrete two-state witness, fixed SHAKE master0'}


def toy_probabilities():
    table=ddt();differences=[]
    for a in range(1,16):
        sums=[0]*16
        for key in range(16):
            counts=collections.Counter(REF.SBOX[REF.SBOX[x]^key]^REF.SBOX[REF.SBOX[x^a]^key] for x in range(16))
            for b in range(16):
                sums[b]+=counts[b]
                markov=sum(table[a][m]*table[m][b] for m in range(16))
                if key==0 and counts[b]*16!=markov and len(differences)<6:
                    differences.append({'input_delta':a,'output_delta':b,'actual_fixed_key_probability':counts[b]/16,'independent_intermediate_key_average':markov/256})
        assert sums==[sum(table[a][m]*table[m][b] for m in range(16)) for b in range(16)]
    assert differences
    return {'evidence':'exact_math','synthetic_only':True,'all15_nonzero_differences_16keys_16inputs':True,
            'Markov_product_equals_independent_key_average':True,'fixed_key_counterexamples':differences}


def positive_controls(ctx):
    from research.structural.query_records import query
    results=[]
    for rounds in (1,2):
        p=(0,0,0,0);q=(1,0,0,0);key=master(0)
        left,right,rows,_=trace(p,q,REF.round_keys(key),rounds)
        value=query(ctx,'exact_control',rounds,rows[-1]['cost']+1)
        if value['result']!='sat':raise AssertionError('pinned exact witness control failed')
        w=value['assignment'];assert w['left']==list(p) and w['right']==list(q)
        assert w['cost']==rows[-1]['cost']
        assert ctx.oracle.crypt(key,rounds,struct.pack('<8I',*p,*q))==struct.pack('<8I',*w['left_output'],*w['right_output'])==struct.pack('<8I',*left,*right)
        value['C_and_independent_Python_replayed']=True
        value['is_unpinned_optimization']=False;results.append(value)
    return results


def run(ctx):
    from research.structural.word_bounds import bounds, graph
    from research.structural.query_records import query
    word={row['rounds']:row['lower_bound'] for row in bounds(graph())['round_bounds']}
    checked=[]
    for key_index in range(4):
        p=struct.unpack('<4I',stream('control',2,0,key_index,0,16));q=(p[0]^1,*p[1:])
        key=master(key_index);schedule=REF.round_keys(key)
        left,right,rows,_=trace(p,q,schedule,28)
        raw=struct.pack('<8I',*p,*q)
        output=ctx.oracle.crypt(key,28,raw)
        assert output==struct.pack('<8I',*left,*right)
        assert all(row['cost']>=word[row['rounds']] for row in rows)
        checked.append({'key_index':key_index,'costs_1_to28':[row['cost'] for row in rows]})
    finite=[];key=master(0);schedule=REF.round_keys(key)
    base=int.from_bytes(stream('base',201,0,0,0,16),'little')&~15
    for rounds in (2,3,4):
        counts=collections.Counter();weights=[]
        for index in range(16):
            p=struct.unpack('<4I',(base|index).to_bytes(16,'little'));q=(p[0]^1,*p[1:])
            a,b,rows,weight=trace(p,q,schedule,rounds)
            actual=ctx.oracle.crypt(key,rounds,struct.pack('<8I',*p,*q));assert actual==struct.pack('<8I',*a,*b)
            counts[tuple(x^y for x,y in zip(a,b))]+=1;weights.append(weight)
        finite.append({'rounds':rounds,'enumerated_plaintexts':16,'input_delta':[1,0,0,0],
            'exact_restricted_event_counts':[{'delta':list(d),'count':c,'probability':c/16} for d,c in sorted(counts.items())],
            'heuristic_weight_min_max':[min(weights),max(weights)],
            'whole128_bit_hull_enumerated':False,'DDT_product_is_actual_probability':False})
    optimization=[]
    for rounds in ([1] if ctx.profile=='smoke' else (1,2)):
        row=query(ctx,'exact',rounds,word[rounds]+1)
        if row['result']=='sat':
            w=row['assignment'];raw=struct.pack('<8I',*w['left'],*w['right'])
            key=bytes.fromhex(w['master_key']);out=ctx.oracle.crypt(key,rounds,raw)
            assert out==struct.pack('<8I',*w['left_output'],*w['right_output'])
            a,b,trace_rows,_=trace(w['left'],w['right'],REF.round_keys(key),rounds)
            assert trace_rows[-1]['cost']==w['cost'];row['C_and_independent_Python_replayed']=True
            row['actual_upper_bound']=w['cost'];row['verified_word_lower_bound']=word[rounds]
            row['optimality_gap']=w['cost']-word[rounds]
        optimization.append(row)
    ctx.accept('differential-concrete-paths-and-finite-probabilities')
    return {'evidence':'mixed: exact finite counts; empirical actual traces; conditional optimization',
            'actual_traces':checked,'finite_spaces':finite,'synthetic_probability_control':toy_probabilities(),
            'exact_optimization':optimization,'exact_positive_controls':positive_controls(ctx),'no_security_bits_conversion':True}
