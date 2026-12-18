"""Sound syntactic support bounds, not probabilities or essential dependencies."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import hashlib
import struct
from research.common.exact_runtime import master_key, plain_blocks

M=2**32-1

def rotate(x,n):return ((x<<n)|(x>>(32-n)))&M

def nibble(mask):return sum(15<<(4*j) for j in range(8) if mask&(15<<(4*j)))

def linear(mask):return mask|rotate(mask,3)|rotate(mask,17)

def carry_up(mask):
    if not mask:return 0
    return (M << ((mask&-mask).bit_length()-1))&M

def fs(mask):return linear(nibble(mask))

def fm(mask):
    y=nibble(mask)
    u=carry_up(y);v=rotate(y,7)
    w=rotate(carry_up(u|v),11)|rotate(y,19)
    return linear(nibble(w))

def support_round(s):
    a,b,c,d=s
    a|=fs(b);c|=fm(d);b|=fm(c);d|=fs(a)
    return [rotate(c,5),rotate(a,13),rotate(d,21),rotate(b,27)]

def support_trace(rounds=8):
    state=[1,0,0,0];trace=[state]
    for _ in range(rounds):state=support_round(state);trace.append(state)
    return trace

def bit_dependencies(rounds=8):
    state=[[1<<(32*w+b) for b in range(32)] for w in range(4)]
    def r(x,n):return [x[(b-n)%32] for b in range(32)]
    def union(*values):return [a|b for a,b in zip(values[0],values[1])] if len(values)==2 else None
    def sub(x):return [x[4*(b//4)]|x[4*(b//4)+1]|x[4*(b//4)+2]|x[4*(b//4)+3] for b in range(32)]
    def l(x):return [a|b|c for a,b,c in zip(x,r(x,3),r(x,17))]
    def add(x,y):
        result=[];carry=0
        for a,b in zip(x,y):carry|=a|b;result.append(carry)
        return result
    def f(x):return l(sub(x))
    def g(x):
        y=sub(x);u=add(y,[0]*32);v=r(y,7)
        w=union(r(add(u,v),11),r(y,19))
        return l(sub(w))
    result=[]
    for number in range(1,rounds+1):
        a,b,c,d=state
        a=union(a,f(b));c=union(c,g(d));b=union(b,g(c));d=union(d,f(a))
        state=[r(c,5),r(a,13),r(d,21),r(b,27)]
        result.append({'round':number,'input_dependency_counts':[[v.bit_count() for v in word] for word in state],
                       'word_dependency_union_sizes':[__import__('functools').reduce(int.__or__,word).bit_count() for word in state]})
    return result

def dependencies(ctx):
    trace=support_trace()
    if trace[2][0]!=0xfc007801 or (~trace[3][1]&M)!=0x001f001f:
        raise AssertionError('support algebra failed known2R/3R bounds')
    checked=0
    for key_index in (0,1,2):
        key=master_key(key_index)
        blocks=[bytes(16),bytes([255])*16]+[plain_blocks('model',r,500,key_index,1) for r in range(1,9)]
        raw=b''.join(p+bytes([p[0]^1])+p[1:] for p in blocks)
        for rounds in range(9):
            out=ctx.oracle.crypt(key,rounds,raw)
            for offset in range(0,len(out),32):
                a=struct.unpack('<4I',out[offset:offset+16]);b=struct.unpack('<4I',out[offset+16:offset+32])
                if any((x^y)&~bound&M for x,y,bound in zip(a,b,trace[rounds])):
                    raise AssertionError('C counterexample outside syntactic support bound')
                checked+=1
    ctx.accept('dependency-map')
    return {'scope':'syntactic overapproximation of input dependencies, key held equal; no probability or observed-influence proof',
            'justification':{'S':'nibble outputs depend only on that nibble','XOR':'union allows cancellation; never infer mandatory activity',
                             'ADD':'output bit j may depend on every operand bit0..j via carry; both FM additions retained',
                             'AND':'same fixed key can suppress data dependence but cannot create it outside the data mask',
                             'order':['a ^= FS(b,k0)','c ^= FM(d,k1)','b ^= FM(updated_c,k2)','d ^= FS(updated_a,k3)','rotate/reorder']},
            'delta_one_support_by_round':[[f'{x:08x}' for x in row] for row in trace],
            'bit_dependency_bounds':bit_dependencies(),'concrete_containment_checks':checked,
            'random_checks_are_not_soundness_proof':True}
