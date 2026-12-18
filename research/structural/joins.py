"""Necessary forward/backward support joins, with explicit hull limitations."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import struct
from research.common.structure_inputs import REF, master, stream
from research.structural.word_bounds import graph
from research.linear.hulls import walsh, parity


def forward(edges,start,n):
    current={start}
    for _ in range(n):current={b for a,b in edges if a in current}
    return current


def backward(edges,end,n):
    current={end}
    for _ in range(n):current={a for a,b in edges if b in current}
    return current


def independent_reachable(edges,start,end,n):
    counts=[int(i==start) for i in range(1,16)]
    for _ in range(n):counts=[sum(counts[a-1] for a in range(1,16) if (a,b) in edges) for b in range(1,16)]
    return bool(counts[end-1])


def derivative_identity(table):
    size=len(table);matrix=walsh(table);checks=0
    for delta in range(size):
        for beta in range(size):
            direct=sum(1-2*parity(beta&(table[x]^table[x^delta])) for x in range(size))
            squared=sum((1-2*parity(alpha&delta))*matrix[alpha][beta]**2 for alpha in range(size))
            assert direct*size==squared;checks+=1
    return checks


def run(ctx):
    rows=[]
    for family in ('differential','linear'):
        edges=graph(family)
        for rounds in ([4] if ctx.profile=='smoke' else ctx.registration['join_rounds']):
            for start,end in ctx.registration['join_support_pairs']:
                a=forward(edges,start,rounds//2);b=backward(edges,end,rounds-rounds//2)
                disjoint=not(a&b)
                assert disjoint != independent_reachable(edges,start,end,rounds)
                rows.append({'family':family,'rounds':rounds,'input_word_support':start,'output_word_support':end,
                    'forward_middle':sorted(a),'backward_middle':sorted(b),'intersection':sorted(a&b),
                    'disjoint':disjoint,'evidence':'verified_bound (necessary support relation)',
                    'meaning':'all possible abstract paths excluded' if disjoint else 'compatibility only; no actual path or nonzero hull claim'})
                ctx.accept(f'join:{family}:{rounds}:{start}:{end}')
    identity_checks=derivative_identity(REF.SBOX)
    actual=[]
    base=int.from_bytes(stream('base',201,0,0,0,16),'little')&~15
    for rounds in (2,3,4):
        plain=b''.join((base|i).to_bytes(16,'little') for i in range(16))
        output=ctx.oracle.crypt(master(0),rounds,plain)
        table=[output[16*i]&1 for i in range(16)]
        identity_checks+=derivative_identity(table)
        actual.append({'rounds':rounds,'variables':4,'output_mask_bit':0,'keys':[0],
                       'scope':'exact Walsh/autocorrelation on the registered restricted cube; not full128-variable correlation or independent samples'})
    ctx.accept('differential-linear-exact-finite-autocorrelation-identity')
    return {'queries':rows,'evidence':'exact finite compatibility and Walsh identities',
        'differential_linear':{'identity':'AC(delta,beta)=sum_alpha (-1)^(alpha.delta)*C(alpha,beta)^2',
            'exact_finite_checks':identity_checks,'restricted_actual_prefixes':actual,
            'independent_midpoint_distribution_assumed':False,'full_cipher_split_probability_claim':False},
        'new_boomerang':'not_run_gate_unmet: no grounded new split/switch relation',
        'zero_correlation_scope':'only exclusion of all necessary support paths can imply zero full hull; one absent trail is insufficient',
        'registered_attack_candidates':[]}
