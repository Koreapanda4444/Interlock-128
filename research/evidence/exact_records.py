"""Package full-run evidence and compare observations independently of local timing."""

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


RESULT_FILES = {
    'foundation': 'foundation.json', 'dependencies': 'dependencies.json',
    'model': 'model_validation.json', 'witnesses': 'witness_controls.json',
    'impossible': 'impossible.json', 'differential': 'differential_discovery.json',
    'differential_validation': 'differential_validation.json', 'integral': 'integral.json',
    'linear': 'linear_discovery.json', 'linear_validation': 'linear_validation.json',
    'boomerang': 'boomerang_discovery.json', 'boomerang_validation': 'boomerang_validation.json',
    'subkey': 'subkey.json', 'master_schedules': 'master_schedules.json',
    'full_round': 'full_round_gate.json', 'independent_full_round': 'independent_full_round.json',
    'costs': 'costs.json', 'negative': 'negative.json',
}
# These fields describe execution, encoding serialization or provenance, rather
# than observations. Their original bytes/hashes remain in the evidence package.
LOCAL_FIELDS = frozenset(('seconds', 'offline_seconds', 'offline_filter_seconds',
    'runtime', 'generator_binding', 'raw_count_file', 'raw_file', 'solver_statistics',
    'statistics', 'smt2_zlib_base64', 'smt2_sha256', 'smt2_bytes'))


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False).encode()).hexdigest()


def observations(value):
    if isinstance(value, dict):
        return {k: observations(v) for k, v in value.items() if k not in LOCAL_FIELDS}
    if isinstance(value, list):
        return [observations(v) for v in value]
    return value


def findings(report):
    stages = report['stages']
    data = lambda name: stages[name]['data']
    attacks = data('subkey')['two_round_experiments']
    boom = data('boomerang_validation')
    return {
        'differential_pairs': data('differential')['pairs'],
        'differential_hypotheses': data('differential')['hypotheses'],
        'differential_holm_rejections': data('differential')['familywise_holm_rejections'],
        'differential_classifications': data('differential_validation')['classifications'],
        'linear_hypotheses': data('linear')['hypotheses'],
        'linear_holm_rejections': data('linear')['familywise_holm_rejections'],
        'linear_classifications': data('linear_validation')['classifications'],
        'integral_structures': data('integral')['structures_exhausted'],
        'integral_blocks': data('integral')['encrypted_blocks'],
        'boomerang_discovery': [{
            'rounds': r, 'successes': sum(x['successes'] for x in data('boomerang')['cohorts'] if x['rounds'] == r),
            'attempts': sum(x['attempts'] for x in data('boomerang')['cohorts'] if x['rounds'] == r)}
            for r in sorted({x['rounds'] for x in data('boomerang')['cohorts']})],
        'boomerang_validation': {label: [{k: row[k] for k in
            ('key_index', 'successes', 'valid_quartets', 'interest_effect_met')}
            for row in rows] for label, rows in boom['cohorts'].items()},
        'subkey': [{'id': x['experiment'], 'tested_keys': len(x['cases']),
            'unique_words': sum(c['whole_target_recovered'] for c in x['cases']),
            'queries_per_key': sorted({c['encrypt_block_queries'] for c in x['cases']}),
            'remaining_candidates': sorted({c['result']['remaining_candidate_box'] for c in x['cases']}),
            'actual_targets_retained': x['all_actual_targets_retained']} for x in attacks],
        'solver': data('negative')['solver'],
        'full_round': data('negative')['full_round'],
        'master_key_recovered': False, 'security_proof': False,
    }


def package(work, destination, source_commit):
    work, destination = Path(work), Path(destination)
    report = json.loads(_relocate(work / 'report.json').read_text())
    if report['status'] != 'complete' or report['profile'] != 'full':
        raise ValueError('only a completed full run can become a recorded full baseline')
    if set(report['stages']) != set(RESULT_FILES) or not report['mandatory_attempts_executed']:
        raise ValueError('all mandatory stages and conditional decisions must be present')
    _relocate(destination).mkdir(parents=True, exist_ok=True)
    entries = {}
    for name, filename in RESULT_FILES.items():
        raw = _relocate(work / (name + '.json')).read_bytes()
        value = json.loads(raw)
        if value != report['stages'][name]:
            raise AssertionError('stage checkpoint/report mismatch: ' + name)
        _relocate(destination / filename).write_bytes(raw)
        entries[name] = {'file': filename, 'status': value['status'],
            'file_sha256': hashlib.sha256(raw).hexdigest(),
            'observations_sha256': canonical_hash(observations(value))}
    summary = {
        'status': report['status'], 'profile': report['profile'], 'source_commit': source_commit,
        'mandatory_attempts_executed': report['mandatory_attempts_executed'],
        'conditional_not_run': report['conditional_not_run'], 'stages': entries,
        'registration_sha256': report['registration_sha256'], 'provenance': report['provenance'],
        'original_report_sha256': hashlib.sha256(_relocate(work / 'report.json').read_bytes()).hexdigest(),
        'supervisor': json.loads(_relocate(work / 'supervisor.json').read_text()),
        'oracle_metrics': report['oracle_metrics'], 'findings': findings(report),
        'comparison_scope': 'observations exclude explicitly listed local timings, paths, solver serialization and provenance; source/binary/original-stage hashes are preserved separately',
        'evidence_packager_sha256': hashlib.sha256(_relocate(Path(__file__)).read_bytes()).hexdigest(),
    }
    _relocate(destination / 'full-summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
    return summary


def verify_records(destination):
    """Check recorded observations against both original bytes and stage hashes."""
    destination = Path(destination)
    summary = json.loads(_relocate(destination / 'full-summary.json').read_text())
    if set(summary['stages']) != set(RESULT_FILES):
        raise AssertionError('recorded full-run stage inventory changed')
    stages = {}
    for name, filename in RESULT_FILES.items():
        entry = summary['stages'][name]
        if entry['file'] != filename:
            raise AssertionError('unexpected stage result path')
        raw = _relocate(destination / filename).read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry['file_sha256']:
            raise AssertionError('recorded stage bytes changed: ' + name)
        value = json.loads(raw)
        if (value['status'] != entry['status'] or
            canonical_hash(observations(value)) != entry['observations_sha256']):
            raise AssertionError('recorded observations changed: ' + name)
        stages[name] = value
    if findings({'stages': stages}) != summary['findings']:
        raise AssertionError('summary claims disagree with underlying results')
    return summary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--destination', type=Path, required=True)
    p.add_argument('--source-commit', required=True)
    args = p.parse_args()
    result = package(args.work, args.destination, args.source_commit)
    print(json.dumps({'status': result['status'], 'stages': len(result['stages']),
                      'conditional_not_run': result['conditional_not_run']}))
