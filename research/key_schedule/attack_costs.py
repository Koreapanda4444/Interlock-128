"""Separate attack costs from laboratory verification and whole-run accounting."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
from research.common.exact_runtime import atomic


def estimate(report):
    stages=report['stages']
    data=lambda name:stages[name]['data']
    subkeys=[]
    for experiment in data('subkey')['two_round_experiments']:
        cases=experiment['cases'];n=len(cases)
        offline=[c['offline_seconds'] for c in cases]
        query_counts=[c['encrypt_block_queries'] for c in cases]
        subkeys.append({'id':experiment['experiment'],'target':'one second-round expanded k3 word,32bits; NOT master key',
            'keys_tested':n,'unique_words_recovered':experiment['target_words_recovered'],
            'encrypt_queries_per_key_min_max':[min(query_counts),max(query_counts)],'decrypt_queries':0,
            'PC_payload_bytes_per_key_min_max':[q*32 for q in (min(query_counts),max(query_counts))],
            'Sbox_evaluations_per_key_min_max':[min(c['result']['Sbox_evaluations'] for c in cases),max(c['result']['Sbox_evaluations'] for c in cases)],
            'offline_filter_seconds':{'min':min(offline),'median':statistics.median(offline),'max':max(offline)},
            'remaining_word_candidates_min_max':[min(c['result']['remaining_candidate_box'] for c in cases),max(c['result']['remaining_candidate_box'] for c in cases)],
            'candidate_search_comparison':'unstructured32-bit word has2^32 candidate words; same-target comparison only; no256-bit-key speedup claim',
            'precomputation':'public32x32 GF(2) inverse,128packed bytes; S/Si tables16packed bytes; no key-specific precomputation',
            'memory':'input PC payload plus at most128 nibble candidates and32 inverse rows; Python object/RSS overhead not equal to packed state',
            'empirical_success_not_all_key_probability':True})
    boom=data('boomerang_validation');cohorts=boom.get('cohorts',{})
    boom_rows=[r for branch in cohorts.values() for r in branch]
    positive=[r for r in boom_rows if r['successes']]
    geometric=[]
    for row in positive:
        p=row['rate'];q=1 if p==1 else math.ceil(math.log(.2)/math.log1p(-p))
        geometric.append({'key_index':row['key_index'],'observed_rate':p,'quartets_for_plugin_80_percent_one_success':q,
                          'block_queries_for_plugin_estimate':4*q})
    discovery=data('differential');validation=data('differential_validation')
    linear=data('linear');linear_v=data('linear_validation')
    return {'attack_targets':subkeys,'boomerang':{'rounds':boom.get('candidate',{}).get('rounds'),
            'oracle_model':'CPA+CCA;2E+2D per attempted quartet','validation_cohorts':len(boom_rows),
            'actual_encrypt_queries':sum(r['encrypt_block_queries'] for r in boom_rows),
            'actual_decrypt_queries':sum(r['decrypt_block_queries'] for r in boom_rows),
            'valid_quartets':sum(r['valid_quartets'] for r in boom_rows),'geometric_plugin_estimates':geometric,
            'estimate_limits':'point-estimate geometric approximation, not a proven all-key success/data bound; no joint confidence claim',
            'memory':'streaming cohort buffers O(N*16) plus query-collision sets; not all samples of all keys at once'},
            'research_data':{'differential_discovery_pairs':discovery['pairs'],
                'differential_validation_pairs':sum(r['n'] for v in validation['cohorts'].values() for r in v),
                'linear_discovery_blocks':linear['plaintext_blocks'],
                'linear_validation_blocks':sum(r['n'] for v in linear_v['cohorts'].values() for r in v),
                'integral_blocks':data('integral')['encrypted_blocks']},
            'runtime':{'pipeline_batch_oracle_metrics':report['oracle_metrics'],
                'elapsed_at_analysis_seconds':report['elapsed_seconds'],
                'batch_metrics_scope':'pipeline-owned adapters include spawn/I/O; separate model/unit-test adapters and legacy schedule requests are not folded into this counter',
                'total_wall_time_scope':'supervisor includes model generation, solver, replay, aggregation and child processes; final supervisor JSON is authoritative',
                'not_estimated_from_product_core_benchmark':True},
            'memory_policy':{'aggregate_limit_bytes':8*1024**3,'worker_processes':1,'RSS_peak_source':'supervisor.json after process exit; not packed attack-state estimates'},
            'solver_queries_in_search':data('impossible')['solver_queries_used'],
            'full_round':{'hypotheses_executed':data('full_round')['full_round_hypotheses_executed'],
                'attack_cost':None,'reason':'no grounded28R connection candidate; no full-round cost or security bound inferred'}}


def costs(ctx):
    ctx.report['elapsed_seconds']=__import__('time').monotonic()-ctx.deadline.start
    result=estimate(ctx.report);ctx.accept('attack-cost-accounting');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();report=json.loads(_relocate(a.report).read_text());result=estimate(report)
    atomic(a.output, {'status': 'complete', 'data': result, 'input_report_sha256': hashlib.sha256(_relocate(a.report).read_bytes()).hexdigest(), 'analysis_source_sha256': hashlib.sha256(_relocate(Path(__file__)).read_bytes()).hexdigest()})
    print(json.dumps({'status':'complete','subkey_targets':len(result['attack_targets']),'output':str(_command_arg(a.output))}))
