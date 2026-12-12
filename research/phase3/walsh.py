"""Exact finite Walsh sums and mask-direction checks, using integer arithmetic."""
from bootstrap import REF


def parity(x):return x.bit_count()&1


def walsh(table):
    size=len(table)
    return [[sum(1-2*parity((a&x)^(b&table[x])) for x in range(size)) for b in range(size)] for a in range(size)]


def transpose(mask):return mask^REF.ror(mask,3)^REF.ror(mask,17)


def inverse_transpose(mask):
    columns=[transpose(1<<i) for i in range(32)]
    rows=[sum(((columns[j]>>i)&1)<<j for j in range(32))|((mask>>i&1)<<32) for i in range(32)]
    for i in range(32):
        pivot=next(j for j in range(i,32) if rows[j]>>i&1)
        rows[i],rows[pivot]=rows[pivot],rows[i]
        for j in range(32):
            if j!=i and rows[j]>>i&1:rows[j]^=rows[i]
    return sum((rows[i]>>32&1)<<i for i in range(32))


def local_checks():
    checks=0;fm_counterexample=False
    for table in ((0,2,3,1),(0,0,1,1)):
        transform=walsh(table)
        for a in range(4):
            for b in range(4):
                for c in range(4):
                    for d in range(4):
                        actual=sum(1-2*parity((a&x)^(b&y)^(c&x)^(d&(y^table[x]))) for x in range(4) for y in range(4))
                        expected=4*transform[a^c][d] if b==d else 0
                        assert actual==expected;checks+=1
        fm_counterexample|=any(transform[0][v] for v in range(1,4))
    assert fm_counterexample
    for x in range(32):
        assert transpose(inverse_transpose(1<<x))==1<<x
        for m in range(32):
            assert parity((1<<m)&REF.linear(1<<x))==parity(transpose(1<<m)&(1<<x));checks+=1
            for n in (3,5,7,9,11,13,17,19,21,27):
                assert parity((1<<m)&REF.rol(1<<x,n))==parity(REF.ror(1<<m,n)&(1<<x));checks+=1
    lat=walsh(REF.SBOX)
    assert all(lat[0][v]==0 and lat[v][0]==0 for v in range(1,16))
    return {'evidence':'exact_math','Walsh_update_identity':'b!=d ->0; b=d -> C_F(a XOR c,d)',
            'source_target_map':[['a','b','FS'],['c','d','FM'],['b','new_c','FM'],['d','new_a','FS']],
            'FS_nonzero_target_requires_nonzero_function_input_mask':True,
            'FM_bijectivity_counterexample_detected':fm_counterexample,
            'L_pullback':'L^T(m)=m XOR ROR(m,3) XOR ROR(m,17)',
            'L_forward_mask':'L^-T, solved from32x32 GF(2), not guessed rotation direction',
            'exhaustive_checks':checks,'signed_LAT':lat}


def run(ctx):
    value=local_checks();ctx.accept('ordered-Walsh-update-identity-and-mask-transpose');return value
