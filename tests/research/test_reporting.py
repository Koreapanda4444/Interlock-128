"""Reject incomplete execution claims and tampered published evidence."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, source_dir as _source_dir, copy_group as _copy_group
import json
from pathlib import Path
import shutil
import tempfile
from research.evidence.exact_records import verify_records
from research.experiments.reduced_round_suite import completion_scope


def main():
    definitions = {'required': (None, True), 'conditional': (None, False)}
    assert not completion_scope({}, definitions)['mandatory_attempts_executed']
    assert not completion_scope({'required': {'status': 'not_run_gate_unmet'}}, definitions)['mandatory_attempts_executed']
    partial = completion_scope({'required': {'status': 'attempted_with_unresolved'}}, definitions)
    assert partial['mandatory_attempts_executed'] and not partial['all_registered_stages_evaluated']
    full = completion_scope({'required': {'status': 'complete'},
                             'conditional': {'status': 'not_run_gate_unmet'}}, definitions)
    assert full['mandatory_attempts_executed'] and full['all_registered_stages_evaluated']
    source = (_source_dir(__file__) / 'results')
    summary = verify_records(source)
    assert summary['findings']['full_round']['hypotheses_executed'] == 0
    assert summary['findings']['subkey'][1]['unique_words'] == 32
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / 'evidence'
        _copy_group(source, target)
        p = target / 'differential_discovery.json'
        value = json.loads(_relocate(p).read_text())
        value['data']['selected_candidates'][0]['count'] += 1
        _relocate(p).write_text(json.dumps(value))
        try:
            verify_records(target)
        except AssertionError:
            pass
        else:
            raise AssertionError('altered research count accepted')
    print(json.dumps({'status': 'passed', 'recorded_stages': len(summary['stages']),
                      'tampered_count_rejected': True, 'partial_run_not_full_execution': True}))


if __name__ == '__main__':
    main()
