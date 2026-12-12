"""Exact component ANF, with separate conservative fixed-key degree analysis."""
import struct
from bootstrap import REF,stream
from circuit import Circuit,Bits,S_ANF,mobius,bits,integer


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
            'Boolean_idempotence_and_cancellation':True,'C_spec_reference_circuit_checks':checks,
            'key_bits_are_plaintext_constants':True,'full128_variable_ANF_expanded':False}
