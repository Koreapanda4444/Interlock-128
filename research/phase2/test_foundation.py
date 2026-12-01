"""Statistical correction, recursive evidence and duplicate/checkpoint contracts."""
import argparse
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from common import Context,atomic,digest,master_key,provenance
from stats_tools import correlation,holm,pvalues,power,wilson


def check(driver):
    root=Path(__file__).resolve().parents[2]
    assert holm([.01,.03,.04])==[.03,.06,.06]
    assert abs(float(pvalues(0,1,.5))-1)<1e-12
    import numpy as np
    assert float(pvalues(np.uint64(0),1024,1e-6))==1.0
    from stats_tools import permutation_tv
    assert permutation_tv(32)==permutation_tv(2**28)
    assert permutation_tv(32)>4*32*32/(2**128-64)
    assert power(16384,.5,.02,64)['adequate']
    assert not power(64,.5,.02,64)['adequate']
    assert correlation(4,8)['squared_unbiased']<0
    assert wilson(0,8)[0]==0 and wilson(8,8)[1]==1
    evidence=provenance(root,driver)
    assert 'research/phase2/registration/protocol.json' in evidence['source_sha256']
    assert 'docs/spec_ko.md' in evidence['source_sha256']
    with tempfile.TemporaryDirectory() as temp:
        args=SimpleNamespace(source=root,driver=driver,work=Path(temp),profile='smoke',budget_seconds=30)
        ctx=Context(args);ctx.accept('only-once')
        try:ctx.accept('only-once')
        except ValueError:pass
        else:raise AssertionError('duplicate aggregation accepted')
        ctx.flush();assert json.loads((Path(temp)/'report.json').read_text())['completed_case_ids']==['only-once']
        assert not list(Path(temp).glob('*.tmp'))
    assert len({master_key(i) for i in range(32)})==32
    return {'status':'passed','holm_known_example':True,'low_power_detected':True,'recursive_manifest':True,
            'atomic_checkpoint':True,'duplicate_aggregation_rejected':True,'key_partitions_unique':True}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--driver',type=Path,required=True)
    print(json.dumps(check(p.parse_args().driver)))
