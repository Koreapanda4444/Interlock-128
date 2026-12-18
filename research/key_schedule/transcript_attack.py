"""Attacker-only reduced-round algorithms: public PC data in, key candidates out.

No master keys, round schedules, verification oracle, or truth callbacks are
accepted or imported by this module. These are not product API entrypoints.
"""
import math
import struct

S=(12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2)
SI=tuple(S.index(x) for x in range(16))
MASK=2**32-1

def rol(x,n):return ((x<<n)|(x>>(32-n)))&MASK

def ror(x,n):return rol(x,32-n)

def linear(x):return x^rol(x,3)^rol(x,17)

def inverse_rows():
    cols=[linear(1<<j) for j in range(32)]
    rows=[sum(((cols[j]>>r)&1)<<j for j in range(32))|(1<<(32+r)) for r in range(32)]
    for c in range(32):
        pivot=next(r for r in range(c,32) if (rows[r]>>c)&1)
        rows[c],rows[pivot]=rows[pivot],rows[c]
        for r in range(32):
            if r!=c and (rows[r]>>c)&1:rows[r]^=rows[c]
    if any((r&MASK)!=(1<<i) for i,r in enumerate(rows)):raise AssertionError('L32 inverse is not full rank')
    return tuple(r>>32 for r in rows)

INVERSE=inverse_rows()

def inverse_linear(x):return sum(((row&x).bit_count()&1)<<i for i,row in enumerate(INVERSE))

def inverse_substitute(x):return sum(SI[(x>>(4*i))&15]<<(4*i) for i in range(8))

def recover_one_round(plain,cipher):
    a,b,_,d=struct.unpack('<4I',plain);o=struct.unpack('<4I',cipher)
    A=ror(o[1],13);D=ror(o[2],21)
    return b^inverse_substitute(inverse_linear(A^a)),A^inverse_substitute(inverse_linear(D^d))


def filter_second_round_last_key(observations):
    candidates=[set(range(16)) for _ in range(8)];evaluations=0;processed=0
    for plain,paired,cipher,paired_cipher in observations:
        p=struct.unpack('<4I',plain);q=struct.unpack('<4I',paired)
        if p[1:]!=q[1:] or p[0]==q[0]:raise ValueError('attack requires a nonzero word0-only chosen input difference')
        c=struct.unpack('<4I',cipher);d=struct.unpack('<4I',paired_cipher)
        a=ror(c[1],13);b=ror(d[1],13);target=inverse_linear(ror(c[2]^d[2],21))
        for position in range(8):
            x=(a>>(4*position))&15;y=(b>>(4*position))&15;delta=(target>>(4*position))&15
            evaluations+=2*len(candidates[position])
            candidates[position]={k for k in candidates[position] if S[x^k]^S[y^k]==delta}
            if not candidates[position]:raise ValueError('2R relation contradicted; attack inapplicable or data corrupted')
        processed+=1
    if not processed:raise ValueError('no attack observations')
    remaining=math.prod(len(c) for c in candidates)
    word=sum(next(iter(c))<<(4*i) for i,c in enumerate(candidates)) if remaining==1 else None
    return {'nibble_candidates':[sorted(c) for c in candidates],'remaining_candidate_box':remaining,
            'log2_candidate_box_reduction':32-math.log2(remaining),'singleton_nibbles':[i for i,c in enumerate(candidates) if len(c)==1],
            'recovered_second_round_k3':word,'processed_pairs':processed,'Sbox_evaluations':evaluations,
            'target':'second-round expanded subkey k3 (32 bits), not 256-bit master key'}
