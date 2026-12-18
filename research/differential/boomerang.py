"""CCA boomerang quartets with explicit degeneracy/query-collision accounting."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
from collections import Counter
from fractions import Fraction
import hashlib
import json
import numpy as np
from research.common.exact_runtime import digest, master_key, plain_blocks
from research.differential.discovery import pairs
from research.differential.events import differences
from research.common.exact_statistics import holm, pvalues, permutation_tv
from research.structural.witness import reference

BETA=(0x04004801).to_bytes(4,'little')+bytes(12)
NULL=1/(2**128-3)
MINIMUM=1/4096


def registration():
    return {'id':'P2-BOOM-v1','revision':1,'rounds':[0,1,2,3,4,5,6,8],'keys':list(range(8)),
            'alpha_words':[1,0,0,0],'beta_words':[0x04004801,0,0,0],'discovery_attempts_per_key':1024,
            'discovery_family':56,'oracle_model':'chosen plaintext AND chosen ciphertext (encryption + decryption)',
            'degenerate_rule':'discard quartets with any repeated point among four plaintexts; separately count',
            'duplicate_rule':'discard every quartet with any ciphertext query shared with any other issued query; no hidden dedup',
            'success':'D(E(p)^beta) XOR D(E(p^alpha)^beta) == alpha with four distinct points',
            'null_conditional_probability':'1/(2^128-3), conditioned on four distinct queries/points',
            'candidate_rule':'highest positive-success nonzero round; then highest rate, ties smallest key',
            'minimum_success_probability':MINIMUM,'A_valid_quartets':16384,'B_keys':list(range(8,24)),
            'B_valid_quartets':16384,'validation_max_attempts':32768,'replication_keys':list(range(24,32)),
            'planning_note':'rare-event-specific threshold registered before any boomerang data; exact binomial power required; not the .02 bit-bias threshold'}


def binding(ctx):
    paths=['research/phase2/'+n for n in ('common.py','oracle.py','boomerang.py','stats_tools.py','registration/protocol.json','registration/boomerang.json')]
    return digest({'files': {p: hashlib.sha256(_relocate(ctx.root / p).read_bytes()).hexdigest() for p in paths}, 'driver': hashlib.sha256(_relocate(ctx.args.driver).read_bytes()).hexdigest()})


def bct():
    s=reference.SBOX;inverse=[s.index(x) for x in range(16)]
    table=[[sum((inverse[s[x]^b]^inverse[s[x^a]^b])==a for x in range(16)) for b in range(16)] for a in range(16)]
    if any(v!=16 for v in table[0]) or any(row[0]!=16 for row in table):raise AssertionError('BCT zero axes mismatch')
    return {'exact':True,'table':table,'maximum_nonzero_axes':max(table[a][b] for a in range(1,16) for b in range(1,16)),
            'whole_FM_or_cipher_probability':False}


def boom_p(successes,valid,attempts):
    if valid==0:return None
    # Four queried points per attempted quartet; conservative coupling inflation.
    return min(1.0,float(pvalues(successes,valid,NULL))+permutation_tv(4*attempts))


def sample(ctx,rounds,key_index,n,label='boomerang',replicate=0):
    key=master_key(key_index)
    plain=plain_blocks(label,rounds,4000,key_index,n,replicate=replicate)
    enc_inputs=pairs(plain,differences()[0]);cipher=ctx.oracle.crypt(key,rounds,enc_inputs)
    c=np.frombuffer(cipher,dtype=np.uint8).reshape(2*n,16)
    shifted=(c^np.frombuffer(BETA,dtype=np.uint8)).tobytes()
    decoded=ctx.oracle.crypt(key,rounds,shifted,decrypt=True)
    p=np.frombuffer(enc_inputs,dtype=np.uint8).reshape(n,2,16)
    q=np.frombuffer(decoded,dtype=np.uint8).reshape(n,2,16)
    degenerate=np.zeros(n,dtype=bool)
    for a in (0,1):
        for b in (0,1):degenerate|=np.all(q[:,a]==p[:,b],axis=1)
    all_queries=[cipher[i:i+16] for i in range(0,len(cipher),16)]+[shifted[i:i+16] for i in range(0,len(shifted),16)]
    frequencies=Counter(all_queries);overlap=np.zeros(n,dtype=bool)
    for i in range(n):
        queries=(cipher[32*i:32*i+16],cipher[32*i+16:32*i+32],shifted[32*i:32*i+16],shifted[32*i+16:32*i+32])
        overlap[i]=any(frequencies[x]>1 for x in queries)
    valid=~degenerate&~overlap
    alpha=np.array([1]+[0]*15,dtype=np.uint8)
    success=valid&np.all((q[:,0]^q[:,1])==alpha,axis=1)
    if rounds==0 and (int(success.sum())!=n or int(valid.sum())!=n):raise AssertionError('identity quartet control failed')
    if rounds<=3:
        schedule=reference.round_keys(key)
        for i in (0,16):
            if reference.encrypt_prefix(enc_inputs[i:i+16],schedule,rounds)!=cipher[i:i+16] or reference.decrypt_prefix(shifted[i:i+16],schedule,rounds)!=decoded[i:i+16]:
                raise AssertionError('independent boomerang E/D orientation mismatch')
    count=int(success.sum());den=int(valid.sum())
    return {'rounds':rounds,'key_index':key_index,'attempts':n,'valid_quartets':den,'successes':count,
            'success_rate':count/den if den else None,'degenerate_quartets':int(degenerate.sum()),
            'overlapping_query_quartets':int(overlap.sum()),'raw_p':boom_p(count,den,n),
            'encrypt_block_queries':2*n,'decrypt_block_queries':2*n,'replicate':replicate,
            'input_sha256':hashlib.sha256(enc_inputs).hexdigest(),'E_and_D_output_sha256':hashlib.sha256(cipher+decoded).hexdigest(),
            '_inputs':enc_inputs}


def boomerang(ctx):
    stored=json.loads(_relocate(ctx.root / 'research/phase2/registration/boomerang.json').read_text())
    if stored!=registration():raise AssertionError('boomerang registration changed')
    rounds=(0,2,4,8) if ctx.profile=='smoke' else (0,1,2,3,4,5,6,8)
    n=16 if ctx.profile=='smoke' else 1024;rows=[]
    for r in rounds:
        for key in ctx.keys:
            row=sample(ctx,r,key,n);row.pop('_inputs')
            ctx.accept(f'boom:{r}:{key}');rows.append(row)
        print(f'boomerang {r}R complete',flush=True)
    tested=[row for row in rows if row['rounds']>0]
    adjusted=holm([r['raw_p'] if r['raw_p'] is not None else 1 for r in tested])
    for row,p in zip(tested,adjusted):row['discovery_holm_p']=p
    positive=[row for row in tested if row['successes']>0]
    candidate=None
    if positive:
        selected=min(positive,key=lambda r:(-r['rounds'],-Fraction(r['successes'],r['valid_quartets']),r['key_index']))
        candidate={'rounds':selected['rounds'],'discovery_key':selected['key_index'],'event':{'p0':NULL,'minimum_success_probability':MINIMUM},
                   'discovery':selected,'oracle_model':stored['oracle_model']}
    return {'profile':ctx.profile,'registration_sha256':digest(stored),'generator_binding':binding(ctx),
            'cohorts':rows,'BCT_component_only':bct(),'candidate':candidate,'candidate_sha256':digest(candidate),
            'actual_master_key_schedules':True,'CPA_claim':False,'null_derivation':'for a fresh nondegenerate quartet, after first inverse output the alpha partner is one of M-3 remaining points',
            'four_query_finite_permutation_inflation':True}
