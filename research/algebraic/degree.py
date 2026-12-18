"""Exact component ANF, with separate conservative fixed-key degree analysis."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import struct
from research.common.structure_inputs import REF, stream
from research.algebraic.boolean_circuit import Circuit, Bits, S_ANF, mobius, bits, integer


def components(ctx):
    degrees=[max(m.bit_count() for m in terms) for terms in S_ANF]
    assert degrees==[2,3,3,3]
    for x in range(16):
        expected=0
        for b,terms in enumerate(S_ANF):
            value=0
            for m in terms:value^=int((x&m)==m)
            expected|=value<<b
        assert expected==REF.SBOX[x]
    # Exact polynomial carry with x*x=x and XOR cancellation, independent of truth Möbius.
    def xor(a,b):return a^b
    def mul(a,b):
        out=set()
        for x in a:
            for y in b:
                value=x|y
                if value in out:out.remove(value)
                else:out.add(value)
        return frozenset(out)
    carry=frozenset();sum_polys=[]
    for i in range(4):
        a=frozenset((1<<i,));b=frozenset((1<<(i+4),))
        sum_polys.append(xor(xor(a,b),carry));carry=xor(xor(mul(a,b),mul(a,carry)),mul(b,carry))
    for bit,p in enumerate(sum_polys):
        actual=mobius([(((x&15)+(x>>4))>>bit)&1 for x in range(256)])
        assert set(p)=={m for m,c in enumerate(actual) if c}
    assert mul(frozenset((1,)),frozenset((1,)))==frozenset((1,))
    circuit=Circuit(Bits());checks=0
    values=[0,1,0xffffffff,0x80000000,0xaaaaaaaa]+list(struct.unpack('<32I',stream('control',202,0,0,0,128)))
    for i,x in enumerate(values):
        key=values[-1-i]
        assert integer(circuit.fs(bits(x),bits(key)))==REF.fs(x,key)
        assert integer(circuit.fm(bits(x),bits(key)))==REF.fm(x,key);checks+=2
    keys=REF.round_keys(bytes(32));state=(0,1,0xffffffff,0x80000000)
    for key in keys:
        encoded=tuple(bits(x) for x in state);k=tuple(bits(x) for x in key)
        out=circuit.forward(encoded,k)
        assert tuple(integer(x) for x in out)==REF.forward(state,key)
        assert tuple(integer(x) for x in circuit.reverse(out,k))==state
        state=REF.forward(state,key);checks+=2
    ctx.accept('algebraic-components-and-Boolean-carry')
    return {'evidence':'exact_math','Sbox_ANF':S_ANF,'Sbox_coordinate_degrees':degrees,
            'carry_sum_degrees':[max(m.bit_count() for m in p) for p in sum_polys],
            'Boolean_idempotence_and_cancellation':True,'independent_Python_circuit_checks':checks,
            'key_bits_are_plaintext_constants':True,'full128_variable_ANF_expanded':False}


class DegreeOps:
    """(degree upper, variable support, known constant or None)."""
    def const(self,value):
        return (-1 if value==0 else 0,0,value)
    def xor(self,a,b):
        if a[2]==0:return b
        if b[2]==0:return a
        if a[2] is not None and b[2] is not None:return self.const(a[2]^b[2])
        return (max(a[0],b[0]),a[1]|b[1],None)
    def and_(self,a,b):
        if a[2]==0 or b[2]==0:return self.const(0)
        if a[2]==1:return b
        if b[2]==1:return a
        support=a[1]|b[1]
        return (min(a[0]+b[0],support.bit_count()),support,None)


def degree_bounds():
    import collections
    ops=DegreeOps();circuit=Circuit(ops)
    initial=tuple([(1,1<<(32*w+i),None) for i in range(32)] for w in range(4))
    key=tuple([(0,0,None)]*32 for _ in range(4))
    result={}
    for direction in ('forward','inverse'):
        state=initial;rows=[]
        for r in range(29):
            values=[v[0] for word in state for v in word]
            rows.append({'rounds':r,'coordinate_upper_bounds':values,
                'coordinate_supports_hex':[format(v[1],'032x') for word in state for v in word],
                'minimum':min(values),'maximum':max(values),
                'distribution':dict(sorted(collections.Counter(values).items()))})
            if r<28:
                state=getattr(circuit,'forward' if direction=='forward' else 'reverse')(state,key)
                # Only permutation output coordinates are known to be balanced.
                state=tuple([(min(d,127),s,c) for d,s,c in word] for word in state)
        result[direction]=rows
    return result


def degree(ctx):
    ops=DegreeOps()
    assert ops.and_((4,15,None),(4,15,None))[0]==4
    assert ops.xor((3,7,None),(3,7,None))[0]==3  # equality of bounds does not prove cancellation
    result=degree_bounds()
    assert all(row['maximum']<=127 for rows in result.values() for row in rows)
    ctx.accept('all-round-forward-and-inverse-degree-upper-bounds')
    return {'evidence':'verified_bound','key_model':'all fixed round schedules, plaintext degree only; key bits are degree0 constants',
        'proof':'XOR degree<=max, product degree<=min(sum,union-support-size); unknown key constants overapproximated; Boolean variable repetition uses support union; only round-permutation coordinates capped127 by balance',
        'exact_cancellation_computed':False,'actual_degree_equal_to_upper_bound':False,
        'directions':result,'first_maximum127':{d:next((row['rounds'] for row in rows if row['maximum']==127),None) for d,rows in result.items()},
        'full_cube_integral_from_general_balance':'128-variable full plaintext XOR of any permutation output coordinate is0; not a practical restricted-cube attack'}
