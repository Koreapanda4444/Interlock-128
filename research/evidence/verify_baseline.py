"""Freeze original code, specification, vectors and result bytes, without copies."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
from research.common.layout import original_bytes, verify as verify_layout
import argparse
import hashlib
import json
from pathlib import Path

BASE = '0df38076c5eb682e1dac1685cdfb8e4a176986d1'


def verify(root, manifest=None):
    root = Path(root)
    manifest = manifest or json.loads(_relocate(_REPO_ROOT / 'research/experiments/registrations/transcript/baseline_manifest.json').read_text())
    verify_layout()
    mismatches = [name for name,digest in manifest['protected_sha256'].items()
                  if hashlib.sha256(original_bytes(name)).hexdigest() != digest]
    if mismatches:
        raise AssertionError('first-phase protected bytes changed: '+repr(mismatches))
    report = json.loads(_relocate(root / 'research/results/full-baseline.json').read_text())
    if report['status'] != 'complete' or len(report['experiments']) != 6:
        raise AssertionError('first-phase recorded experiment baseline incomplete')
    data = report['experiments']
    if data['recovery']['data']['recovered_bits_per_key'] != 64 or data['constraints']['data']['three_round_violations'] != 0:
        raise AssertionError('first-phase result identity changed')
    return {'status':'passed','baseline_commit':BASE,'protected_files':len(manifest['protected_sha256']),
            'first_phase_recorded_stages':6,'results_are_historical_not_new_runs':True, 'source_check':'immutable original source archive; live core/evidence checked separately'}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=_REPO_ROOT)
    print(json.dumps(verify(p.parse_args().source),sort_keys=True))
