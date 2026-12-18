"""Frozen CCA candidate, independent A/B/replication and explicit query costs."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import hashlib
import json
from research.differential.boomerang import binding, boom_p, registration, sample, NULL, MINIMUM
from research.common.exact_runtime import digest, master_key, plain_blocks
from research.differential.discovery import pairs
from research.differential.events import differences
from research.common.exact_statistics import holm, power, wilson


def validate_boomerang(ctx):
    frozen=ctx.load('boomerang')
    if frozen['profile']!=ctx.profile or frozen['generator_binding']!=binding(ctx) or frozen['registration_sha256']!=digest(registration()):
        raise AssertionError('stale boomerang registration/generator/binary')
    candidate=frozen['candidate']
    if digest(candidate)!=frozen['candidate_sha256']:raise AssertionError('boomerang candidate reselected')
    if candidate is None:return {'_status':'not_run_gate_unmet','reason':'no nondegenerate positive-success candidate','executed_quartets':0}
    n=64 if ctx.profile=='smoke' else 16384;r=candidate['rounds']
    sizes={'A':1,'B':len(ctx.new_keys),'replication':8}
    plans={name:power(n,NULL,MINIMUM,m) for name,m in sizes.items()}
    confirmatory=ctx.profile=='full' and all(p['adequate'] for p in plans.values())
    if ctx.profile=='full' and not confirmatory:raise AssertionError('boomerang validation power insufficient before data')
    rows={'A':[],'B':[],'replication':[]};seen=set()
    old=plain_blocks('boomerang',r,4000,candidate['discovery_key'],16 if ctx.profile=='smoke' else 1024)
    original=pairs(old,differences()[0]);discovery_inputs={original[j:j+16] for j in range(0,len(original),16)}
    def cohort(label,key):
        attempts=valid=successes=degenerate=overlap=0;fingerprint=hashlib.sha256();reps=0
        while valid<n and attempts<2*n:
            take=min(n-valid,2*n-attempts)
            row=sample(ctx,r,key,take,label,replicate=reps);inputs=row.pop('_inputs')
            fresh={inputs[j:j+16] for j in range(0,len(inputs),16)}
            if fresh&seen or fresh&discovery_inputs:raise AssertionError('boomerang validation input reuse')
            seen.update(fresh);fingerprint.update(inputs)
            attempts+=take;valid+=row['valid_quartets'];successes+=row['successes']
            degenerate+=row['degenerate_quartets'];overlap+=row['overlapping_query_quartets'];reps+=1
        if valid<n:raise RuntimeError('registered max attempts exhausted before valid-quartet goal; not a completed confirmation')
        ctx.accept(f'boom-validation:{label}:{key}')
        return {'key_index':key,'label':label,'rounds':r,'valid_quartets':valid,'attempts':attempts,'successes':successes,
                'rate':successes/valid,'raw_p':boom_p(successes,valid,attempts),'wilson95':wilson(successes,valid),
                'degenerate_quartets':degenerate,'overlapping_query_quartets':overlap,'input_sha256':fingerprint.hexdigest(),
                'encrypt_block_queries':2*attempts,'decrypt_block_queries':2*attempts,
                'interest_effect_met':successes/valid>=MINIMUM}
    rows['A'].append(cohort('same-key',candidate['discovery_key']))
    for key in ctx.new_keys:rows['B'].append(cohort('new-key',key))
    for name in ('A','B'):
        for row,p in zip(rows[name],holm([r['raw_p'] for r in rows[name]])):row['holm_p']=p
    triggered=confirmatory and any(row['holm_p']<=.05 for name in ('A','B') for row in rows[name])
    if triggered:
        for key in range(24,32):rows['replication'].append(cohort('replication',key))
        for row,p in zip(rows['replication'],holm([r['raw_p'] for r in rows['replication']])):row['holm_p']=p
    a=rows['A'][0];b=[row for row in rows['B'] if row['holm_p']<=.05 and row['interest_effect_met']]
    a_ok=confirmatory and a['holm_p']<=.05 and a['interest_effect_met']
    return {'candidate':candidate,'frozen_sha256':digest(candidate),'cohorts':rows,'power_plans_before_data':plans,
            'confirmatory':confirmatory,'A_reproduced':a_ok,'B_reproduced_keys':[row['key_index'] for row in b] if confirmatory else [],
            'replication_entered':triggered,'registered_family_sizes':sizes,'oracle_model':'chosen plaintext + chosen ciphertext',
            'full_round_statistical_gate_met':r==8 and a_ok and len(b)>=2,
            'full_28_round_attack':False,'candidate_reselection':False,'cross_cohort_plaintext_overlap':0}
