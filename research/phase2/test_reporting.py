"""Reject incomplete execution claims and tampered published evidence."""
import json
from pathlib import Path
import shutil
import tempfile
from evidence import verify_records
from run import completion_scope


def main():
    definitions = {'required': (None, True), 'conditional': (None, False)}
    assert not completion_scope({}, definitions)['mandatory_attempts_executed']
    assert not completion_scope({'required': {'status': 'not_run_gate_unmet'}}, definitions)['mandatory_attempts_executed']
    partial = completion_scope({'required': {'status': 'attempted_with_unresolved'}}, definitions)
    assert partial['mandatory_attempts_executed'] and not partial['all_registered_stages_evaluated']
    full = completion_scope({'required': {'status': 'complete'},
                             'conditional': {'status': 'not_run_gate_unmet'}}, definitions)
    assert full['mandatory_attempts_executed'] and full['all_registered_stages_evaluated']
    source = Path(__file__).with_name('results')
    summary = verify_records(source)
    assert summary['findings']['full_round']['hypotheses_executed'] == 0
    assert summary['findings']['subkey'][1]['unique_words'] == 32
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / 'evidence'
        shutil.copytree(source, target)
        p = target / 'differential_discovery.json'
        value = json.loads(p.read_text())
        value['data']['selected_candidates'][0]['count'] += 1
        p.write_text(json.dumps(value))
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
