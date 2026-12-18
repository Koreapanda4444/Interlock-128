"""Statistical correction, recursive evidence and duplicate/checkpoint contracts."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, glob_paths as _glob_paths
import argparse
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from research.common.exact_runtime import Context, atomic, digest, master_key, provenance
from research.common.exact_statistics import correlation, holm, pvalues, power, wilson


def check(driver):
    root=_REPO_ROOT
    assert holm([.01,.03,.04])==[.03,.06,.06]
    assert abs(float(pvalues(0,1,.5))-1)<1e-12
    import numpy as np
    assert float(pvalues(np.uint64(0),1024,1e-6))==1.0
    from research.common.exact_statistics import permutation_tv
    assert permutation_tv(32)==permutation_tv(2**28)
    assert permutation_tv(32)>4*32*32/(2**128-64)
    assert power(16384,.5,.02,64)['adequate']
    assert not power(64,.5,.02,64)['adequate']
    assert correlation(4,8)['squared_unbiased']<0
    assert wilson(0,8)[0]==0 and wilson(8,8)[1]==1
    evidence=provenance(root,driver)
    assert 'research/experiments/registrations/transcript/protocol.json' in evidence['source_sha256']
    assert 'docs/spec_ko.md' in evidence['source_sha256']
    with tempfile.TemporaryDirectory() as temp:
        args=SimpleNamespace(source=root,driver=driver,work=Path(temp),profile='smoke',budget_seconds=30)
        ctx=Context(args);ctx.accept('only-once')
        try:ctx.accept('only-once')
        except ValueError:pass
        else:raise AssertionError('duplicate aggregation accepted')
        ctx.flush();assert json.loads(_relocate(Path(temp) / 'report.json').read_text())['completed_case_ids']==['only-once']
        assert not list(_glob_paths(Path(temp), '*.tmp', recursive=False))
    assert len({master_key(i) for i in range(32)})==32
    return {'status':'passed','holm_known_example':True,'low_power_detected':True,'recursive_manifest':True,
            'atomic_checkpoint':True,'duplicate_aggregation_rejected':True,'key_partitions_unique':True}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--driver',type=Path,required=True)
    print(json.dumps(check(p.parse_args().driver)))
