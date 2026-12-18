"""Confirm only a pre-existing structural exclusion on independent keys/bases."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import json
import numpy as np
from research.common.structure_inputs import ROOT, master, digest
from research.algebraic.subspaces import cube


def stage(ctx,name):
    if name in ctx.report['stages']:return ctx.report['stages'][name]['data']
    return json.loads(_relocate(ROOT / 'research/phase3/results' / f'{name}.json').read_text())['data']


def integrals(ctx):
    source=stage(ctx,'monomial');candidates=source['certified_integral_candidates']
    selected=sorted(candidates,key=lambda c:(c['rounds'],c['structure'],c['output_bit']))[:8]
    frozen=digest(selected)
    if not selected:
        ctx.accept('integral-independent-validation-gate')
        return {'_status':'not_run_gate_unmet','gate_evaluated':True,'candidates':0,
            'reason':'no registered full-cube monomial exclusion at4/5/6/8/12/28R',
            'checks_executed':0,'universal_integral_discovered':False,'missing_is_not_negative':True}
    definitions=ctx.registration['structures'];by_id={s['id']:(i,s) for i,s in enumerate(definitions)}
    rows=[]
    for candidate in selected:
        index,s=by_id[candidate['structure']]
        groups=[('same-key',[0]),('new-key',list(range(8,24))),('replication',list(range(24,32)))]
        for label,keys in groups:
            for key_index in keys:
                for base in range(2):
                    plain=cube(s,index,key_index,base,label)
                    out=ctx.oracle.crypt(master(key_index),candidate['rounds'],plain)
                    parity=np.bitwise_xor.reduce(np.frombuffer(out,dtype=np.uint8).reshape(-1,16),axis=0)
                    bit=candidate['output_bit'];balanced=not (int(parity[bit//8])>>(bit%8)&1)
                    if not balanced:raise AssertionError('counterexample to claimed universal monomial exclusion')
                    rows.append({'candidate':candidate,'label':label,'key_index':key_index,'base':base,'balanced':balanced,'blocks':1<<s['dimension']})
                    ctx.accept(f'integral-confirm:{candidate["structure"]}:{candidate["rounds"]}:{label}:{key_index}:{base}')
    assert frozen==digest(selected)
    return {'evidence':'empirical independent reproduction of deterministic support exclusion','frozen_sha256':frozen,
        'cohorts':rows,'checks_executed':len(rows),'not_a_statistical_proof_all_keys':True}


def candidates(ctx):
    joins=stage(ctx,'joins');monomial=stage(ctx,'monomial')
    actual_exclusions=[q for q in monomial['queries'] if q['excluded']]
    if actual_exclusions!=monomial['certified_integral_candidates']:
        raise AssertionError('integral candidate inventory disagrees with model query outcomes')
    join_exclusions=[q for q in joins['queries'] if q['disjoint']]
    if actual_exclusions or join_exclusions:
        raise AssertionError('new structural exclusion needs an explicit registered attacker/data model; cannot silently label it no-candidate')
    new_boomerang=False
    # A support compatibility result is not a distinguisher; neither SAT nor a
    # zero-correlation identity supplies a .02 empirical bias by itself.
    attack_ready=[]
    ctx.accept('independent-attack-and28R-gates')
    return {'_status':'not_run_gate_unmet','gate_evaluated':True,'attack_ready_candidates':attack_ready,
        'formal_join_exclusions':sum(r['disjoint'] for r in joins['queries']),
        'formal_integral_exclusions':len(monomial['certified_integral_candidates']),
        'new_boomerang_switch_basis':new_boomerang,'phase2_boomerang_recounted_as_new':False,
        'full28_attack_hypotheses_tested':0,'reason':'no registered, actually applicable full-round attack/data relation',
        'CPA_CCA_or_related_key_experiment_executed':False,'full28_negative_or_security_proof':False}
