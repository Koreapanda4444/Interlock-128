"""Distinguish failed detections, inadequate power, unresolved queries and no entry."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import argparse
import hashlib
import json
from pathlib import Path
from research.common.exact_runtime import atomic


def classify(report):
    stages=report['stages'];data=lambda name:stages[name]['data']
    queries=data('impossible')['queries']
    unknown=[q['query']['id'] for q in queries if q['result'] in ('unknown','timeout')]
    observations=[]
    for name in ('differential_validation','linear_validation'):
        d=data(name)
        observations.append({'family':name,'confirmatory_at_registered_effect':d['confirmatory_at_planned_effect'],
            'classifications':d['classifications'],'additional_replication_not_entered':d['replication_not_entered'],
            'meaning':'failure to reproduce the selected hypotheses at specified effect; not absence of smaller effects, weak keys or all other masks'})
    boom=data('boomerang');failed_rounds=[]
    for rounds in sorted({r['rounds'] for r in boom['cohorts']}):
        rows=[r for r in boom['cohorts'] if r['rounds']==rounds]
        if rounds>0 and sum(r['successes'] for r in rows)==0:
            failed_rounds.append({'rounds':rounds,'attempts':sum(r['attempts'] for r in rows),'successes':0,
                                  'scope':'one registered alpha/beta, eight sample keys; not all boomerangs'})
    full=data('full_round')
    return {'solver':{'attempted_queries':len(queries),'sat':sum(q['result']=='sat' for q in queries),
                     'unsat':sum(q['result']=='unsat' for q in queries),'unknown_or_timeout':unknown,
                     'external_UNSAT_proof_checker_run':False,'unknown_is_not_unsat':True},
            'statistical_confirmations':observations,'discovery_power_scope':'discovery is exploratory; only selected A/B hypotheses have planned effect-power guarantees',
            'integral':{'structures_exhausted':data('integral')['structures_exhausted'],
                        'conditional_groups_entered':data('integral')['conditional_groups_entered'],
                        'universal_key_basepoint_or_higher_order_claim':False},
            'boomerang_zero_success_observations':failed_rounds,
            'full_round':{'execution_status':stages['full_round']['status'],
                          'hypotheses_executed':full['full_round_hypotheses_executed'],
                          'independent_status':stages.get('independent_full_round',{}).get('status','not_in_source_run'),
                          'meaning':'connection candidate unavailable; unperformed28R tests are not negative findings'},
            'unsearched':['all trails/hulls and rigorous probability bounds','other boomerang splits/switches',
                         'MITM','related-master-key attacks','algebraic attacks','higher-order/larger integral structures',
                         'all multiword input differences and all output/linear masks','full-round subkey/master recovery'],
            'research_execution_scope':'mandatory registered cases complete if enclosing run complete; conditional cases are reported separately',
            'security_approval_or_28R_safety_proof':False}


def negative(ctx):
    result=classify(ctx.report);ctx.accept('negative-unresolved-classification');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();report=json.loads(_relocate(a.report).read_text());result=classify(report)
    atomic(a.output, {'status': 'complete', 'data': result, 'input_sha256': hashlib.sha256(_relocate(a.report).read_bytes()).hexdigest(), 'analysis_source_sha256': hashlib.sha256(_relocate(Path(__file__)).read_bytes()).hexdigest()})
    print(json.dumps({'status':'complete','unknown_queries':len(result['solver']['unknown_or_timeout']),'28R':result['full_round']['execution_status']}))
