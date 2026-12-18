"""Frozen-candidate A/B verification; no sign agreement or reselection requirement."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import hashlib
from research.common.exact_runtime import digest
from research.common.exact_statistics import pvalues, holm, power, wilson, correlation


def confirm(ctx,candidates,observe,stage_name,linear=False):
    before=digest(candidates);n=ctx.validation_samples
    families={'A':len(candidates),'B':len(candidates)*len(ctx.new_keys),'replication':len(candidates)*8}
    plans={label:[power(n,c['event']['p0'],.02,size) for c in candidates] for label,size in families.items()}
    confirmatory=ctx.profile=='full' and all(p['adequate'] for rows in plans.values() for p in rows)
    if ctx.profile=='full' and not confirmatory:raise AssertionError('insufficient confirmatory power before validation')
    rows={'A':[],'B':[],'replication':[]};seen=[set() for _ in candidates]
    def observe_one(index,label,key):
        candidate=candidates[index]
        observation=observe(ctx,candidate,label,key,n)
        raw=observation.pop('_inputs')
        inputs={raw[j:j+16] for j in range(0,len(raw),16)}
        if seen[index]&inputs:raise AssertionError('plaintext reuse across independent validation cohorts')
        seen[index]|=inputs
        p0=candidate['event']['p0'];count=observation['count']
        if not 0<=count<=n:raise AssertionError('count out of range')
        row={'candidate':index,'rounds':candidate['rounds'],'key_index':key,'sample_label':label,'n':n,
             'count':count,'p0':p0,'observed_probability':count/n,'effect':count/n-p0,
             'raw_p':float(pvalues(count,n,p0)),'wilson95':wilson(count,n),'interest_effect_met':abs(count/n-p0)>=.02,**observation}
        if linear:
            row['correlation']=correlation(count,n)
            row['rho_wilson95']=[2*x-1 for x in row['wilson95']]
        ctx.accept(f'{stage_name}:{index}:{label}:{key}')
        return row
    for i,candidate in enumerate(candidates):
        rows['A'].append(observe_one(i,'same-key',candidate['discovery_key']))
        for key in ctx.new_keys:rows['B'].append(observe_one(i,'new-key',key))
        ctx.save(stage_name,{'cohorts':rows,'frozen_sha256':before,'power_plans':plans},'running')
        print(f'{stage_name}: candidate {i+1}/{len(candidates)} A/B complete',flush=True)
    for label in ('A','B'):
        corrected=holm([r['raw_p'] for r in rows[label]])
        for row,adjusted in zip(rows[label],corrected):row['holm_p']=adjusted
    triggered=[]
    if confirmatory:
        for i in range(len(candidates)):
            if any(row['candidate']==i and row['holm_p']<=.05 for label in ('A','B') for row in rows[label]):triggered.append(i)
    # The preregistered replication family is retained even for skipped gates.
    for i in triggered:
        for key in range(24,32):rows['replication'].append(observe_one(i,'replication',key))
    corrected=holm([r['raw_p'] for r in rows['replication']]+[1.0]*(families['replication']-len(rows['replication'])))
    for row,adjusted in zip(rows['replication'],corrected):row['holm_p']=adjusted
    classifications=[]
    for i,candidate in enumerate(candidates):
        a=rows['A'][i];b=[r for r in rows['B'] if r['candidate']==i]
        a_ok=confirmatory and a['holm_p']<=.05 and a['interest_effect_met']
        b_ok=[r for r in b if confirmatory and r['holm_p']<=.05 and r['interest_effect_met']]
        if a_ok and b_ok:classification='selected-key reproduction and some new-key observations'
        elif a_ok:classification='key-specific reproduction / weak-key candidate'
        elif b_ok:classification='new-key-dependent observation; selected key not independently reproduced'
        else:classification='not reproduced at registered effect' if confirmatory else 'exploratory_low_power_smoke'
        classifications.append({'candidate':i,'rounds':candidate['rounds'],'A_reproduced_at_interest':a_ok,
                                'B_keys_at_interest':[r['key_index'] for r in b_ok],'classification':classification,
                                'replication_entered':i in triggered,
                                'full_round_statistical_gate_met':candidate['rounds']==8 and a_ok and len(b_ok)>=2})
    if digest(candidates)!=before:raise AssertionError('candidate mutated or reselected during validation')
    return {'frozen_candidates':candidates,'frozen_sha256':before,'cohorts':rows,'power_plans_before_results':plans,
            'registered_family_sizes':families,'confirmatory_at_planned_effect':confirmatory,'classifications':classifications,
            'replication_not_entered':[i for i in range(len(candidates)) if i not in triggered],
            'replication_missing_tests_not_reported_success':True,'Holm_alpha_per_named_family':.05,
            'no_joint_95_percent_claim_across_families':True,'candidate_reselection':False,
            'linear_sign_agreement_required':False,'cross_cohort_plaintext_overlap':0}
