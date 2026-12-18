"""Consolidate the actual structural evidence, including mandatory28R work."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

from research.algebraic.structure_confirmation import stage


def run(ctx):
    differential=stage(ctx,'differential_word');linear=stage(ctx,'linear_word')
    algebra=stage(ctx,'degree');subspaces=stage(ctx,'subspaces');monomial=stage(ctx,'monomial')
    db={q['rounds']:q for q in stage(ctx,'differential_bits')['optimized_bounds']}
    lb={q['rounds']:q for q in stage(ctx,'linear_bits')['optimized_bounds']}
    rows=[]
    for d,l in zip(differential['round_bounds'],linear['round_bounds']):
        r=d['rounds'];degree=algebra['directions']['forward'][r];inverse=algebra['directions']['inverse'][r]
        selected=[v['maximum'] for k,v in subspaces['group_summary'].items() if k.endswith(f'/r{r}')]
        rows.append({'rounds':r,'verified_differential_word_lower':d['lower_bound'],
            'verified_linear_FS_word_lower':l['lower_bound'],
            'differential_strengthening':db.get(r),'linear_strengthening':lb.get(r),
            'linear_single_Walsh_expansion_term_abs_bound':f'2^-{l["lower_bound"]}',
            'full_cipher_correlation_bound':None,'full_cipher_differential_probability_bound':None,
            'forward_degree_max_upper':degree['maximum'],'inverse_degree_max_upper':inverse['maximum'],
            'selected_key_restriction_degree_max_seen':max(selected) if selected else None,
            'restriction_is_exact_full_degree':False,
            'integral_queries':[q for q in monomial['queries'] if q['rounds']==r]})
    coverage={'word_bounds_1_to28':len(rows)==28,'degree_0_to28_both_directions':all(len(v)==29 for v in algebra['directions'].values()),
        'differential_bit28_attempted':28 in db,'linear_bit28_attempted':28 in lb,
        'exact28_cases':sum(v['cases'] for k,v in subspaces['group_summary'].items() if k.endswith('/r28')),
        'monomial28_queries':sum(q['rounds']==28 for q in monomial['queries']),
        'actual28_prefix_control':'performed by foundation and concrete path stages'}
    if ctx.profile=='full':
        assert all(coverage[k] for k in ('word_bounds_1_to28','degree_0_to28_both_directions','differential_bit28_attempted','linear_bit28_attempted'))
        assert coverage['exact28_cases']==200 and coverage['monomial28_queries']==6
        assert subspaces['cases']==2000 and subspaces['encrypted_blocks']==8038400
    unresolved=[{'family':family,'rounds':q['rounds'],'status':q['result']} for family,values in (('differential',db),('linear',lb)) for q in values.values() if q['result'] in ('unknown','timeout')]
    exact=stage(ctx,'differential_paths')['exact_optimization']
    unresolved += [{'family':'exact-two-state-optimization','rounds':q['rounds'],'status':q['result']} for q in exact if q['result'] in ('unknown','timeout')]
    ctx.accept('full-round-structural-evidence-consolidated')
    return {'evidence':'mixed, retained per model','rows':rows,'mandatory_28R_coverage':coverage,
        'unresolved_solver_questions':unresolved,'UNSAT_external_proof_checker_run':False,
        'new_full28_attack':'not_run_gate_unmet','full28_security_proved':False,
        'previous_reproduced_attack_scope':{'phase':'phase2 baseline only','rounds':2,
            'target':'32-bit expanded k3; not256-bit master','CPA_encryptions_per_key':512,
            'keys_tested':32,'CCA_boomerang_separate_model':True},
        'new_empirical_attack_success':False,'all_registered_model_questions_solved':not unresolved,
        'not_solved_is_not_not_executed':True}
