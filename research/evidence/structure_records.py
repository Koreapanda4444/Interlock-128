"""Raw artifact integrity and deterministic observations are separate records."""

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
import shutil
from research.common.structure_inputs import ROOT, digest
from research.common.structure_runtime import STAGES, atomic

VARIABLE_FIELDS={'generation_and_serialization_seconds','wall_seconds','solver_seconds','archive',
    'raw_smt2_sha256','raw_smt2_bytes','compressed_bytes','raw_file'}
VARIABLE_SOLVER_FIELDS={'optimized_bounds','exact_optimization','differential_strengthening',
    'linear_strengthening','unresolved_solver_questions','all_registered_model_questions_solved'}


def observation(value):
    if isinstance(value,dict):return {k:observation(v) for k,v in value.items() if k not in VARIABLE_FIELDS|VARIABLE_SOLVER_FIELDS}
    if isinstance(value,list):return [observation(x) for x in value]
    return value


def package(work,destination):
    work=Path(work);destination=Path(destination)
    report=json.loads(_relocate(work / 'report.json').read_text())
    assert report['status']=='complete' and report['profile']=='full' and report['execution_complete']
    assert set(report['stages'])==set(STAGES)
    result_hashes={};observation_hashes={}
    for name,value in report['stages'].items():
        path=work/(name+'.json');raw=_relocate(path).read_bytes();assert json.loads(raw)==value
        shutil.copyfile(path,destination/path.name)
        result_hashes[path.name]=hashlib.sha256(raw).hexdigest()
        observation_hashes[name]=digest(observation(value))
    manifest={'schema_revision':1,'profile':'full','status':'complete','execution_complete':True,
        'registration_sha256':report['registration_sha256'],'provenance':report['provenance'],
        'experiment_commit':report['experiment_commit'],'source_worktree_dirty':report['source_worktree_dirty'],
        'result_sha256':result_hashes,'observation_sha256':observation_hashes,
        'original_report_sha256':hashlib.sha256(_relocate(work / 'report.json').read_bytes()).hexdigest(),
        'supervisor':json.loads(_relocate(work / 'supervisor.json').read_text()),
        'oracle_metrics':report['oracle_metrics'],'solver_queries':report['solver_queries'],
        'solver_result_comparison':'timeout/SAT assignments and any solver-conditional strengthening are retained in raw records but excluded from deterministic replay equality; every query is independently scope/assignment-checked',
        'new_full28_attack':'not_run_gate_unmet','security_proof':False}
    atomic(destination/'manifest.json',manifest)
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--destination',type=Path,default=ROOT/'research/phase3/results')
    args=p.parse_args();v=package(args.work,args.destination)
    print(json.dumps({'stages':len(v['result_sha256']),'status':v['status']}))
