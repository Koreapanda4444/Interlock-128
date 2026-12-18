"""Exact finite Walsh sums and mask-direction checks, using integer arithmetic."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

from research.common.structure_inputs import REF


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
    value=local_checks();ctx.accept('ordered-Walsh-update-identity-and-mask-transpose')
    if 'hull_control' in globals():value['hull_control']=hull_control()
    return value


def hull_control():
    import numpy as np
    f=(0,1,3,6,7,4,5,2);g=(0,0,1,1,2,3,5,6);n=64
    first=[(x&7)|(((x>>3)^f[x&7])<<3) for x in range(n)]
    second=[((x&7)^g[x>>3])|(x&56) for x in range(n)]
    final=[first[second[first[x]]] for x in range(n)]
    w1=np.array(walsh(first),dtype=np.int64);w2=np.array(walsh(second),dtype=np.int64)
    we=np.array(walsh(final),dtype=np.int64)
    assert np.array_equal(w1@w2@w1,we*n*n)
    cancellation=None
    for a in range(1,n):
        for b in range(1,n):
            if we[a,b]:continue
            terms=w1[a,:,None]*w2*w1[:,b][None,:]
            positive=int(terms[terms>0].sum());negative=int(terms[terms<0].sum())
            if positive and negative:
                assert positive+negative==0
                cancellation={'input_mask':a,'output_mask':b,'nonzero_trail_terms':int(np.count_nonzero(terms)),
                    'positive_sum_numerator':positive,'negative_sum_numerator':negative,
                    'normalization_denominator':n**3,'exact_hull_correlation':0};break
        if cancellation:break
    assert cancellation
    base=walsh(REF.SBOX)
    for key in range(16):
        shifted=walsh([REF.SBOX[x^key] for x in range(16)])
        assert all(shifted[a][b]==(1-2*parity(a&key))*base[a][b] for a in range(16) for b in range(16))
    return {'evidence':'exact_math','synthetic_only':True,'state_bits':6,
            'all4096_Walsh_composition_entries_verified':True,'signed_trail_cancellation':cancellation,
            'all16_Sbox_key_shift_sign_matrices_verified':True,
            'actual_Interlock_hull_or_ELP_claim':False,
            'meaning':'same-key Walsh matrices compose exactly, with a sum over all intermediate masks; a single trail term is not the hull'}
