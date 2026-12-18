"""Phase-three orchestration: reuse frozen atomic storage, provenance and C oracle."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, glob_paths as _glob_paths
import importlib
import importlib.metadata
import json
import sys
import subprocess
import time
from pathlib import Path
from research.common.structure_inputs import ROOT, ORACLE, frozen, load, digest


COMMON = load('p3_frozen_common', 'research/common/exact_runtime.py')
atomic = COMMON.atomic
STAGES = {
 'foundation': ('foundation', 'run'), 'components': ('algebra', 'components'),
 'differential_word': ('words', 'differential'), 'linear_word': ('words', 'linear'),
 'degree': ('algebra', 'degree'), 'subspaces': ('subspaces', 'run'),
 'differential_bits': ('propagation', 'run'), 'differential_paths': ('paths', 'run'),
 'linear_bits': ('linear_model', 'run'), 'linear_hulls': ('walsh', 'run'),
 'monomial': ('monomial', 'run'), 'integral_validation': ('confirmation', 'integrals'),
 'joins': ('joins', 'run'), 'key_models': ('assumptions', 'run'),
 'candidates': ('confirmation', 'candidates'), 'consolidation': ('reporting', 'run'),
 'verification': ('verify', 'run'),
}
CONDITIONAL = {'integral_validation','candidates'}


class Deadline:
    def __init__(self, seconds):
        self.start = time.monotonic(); self.end = self.start + seconds
    def remaining(self):
        value = self.end - time.monotonic()
        if value <= 0: raise TimeoutError('phase-three total elapsed budget exhausted')
        return value


class Context:
    def __init__(self, args):
        self.work = args.work.resolve(); self.profile = args.profile
        self.driver = args.driver.resolve(); self.deadline = Deadline(args.budget_seconds)
        self.oracle = ORACLE.BatchOracle(self.driver, self.deadline)
        self.registration = json.loads(_relocate(ROOT / 'research/phase3/registration/protocol.json').read_text())
        self.cases = set(); self.solver_queries = 0
        provenance = COMMON.provenance(ROOT,self.driver)
        provenance['source_sha256'] = {k:v for k,v in provenance['source_sha256'].items() if '/results/' not in k}
        p = ROOT/'docs/phase3/protocol_ko.md'
        import hashlib
        provenance['source_sha256']['docs/phase3/protocol_ko.md'] = hashlib.sha256(_relocate(p).read_bytes()).hexdigest()
        for folder,pattern in (('docs/phase3','*.md'),('.github/workflows','*.yml')):
            for path in _glob_paths(ROOT / folder, pattern, recursive=False):
                if path.name in ('progress_ko.md','report_ko.md','acceptance_ko.md'):continue
                provenance['source_sha256'][path.relative_to(ROOT).as_posix()]=hashlib.sha256(_relocate(path).read_bytes()).hexdigest()
        provenance['source_manifest_sha256'] = digest(provenance['source_sha256'])
        self.report = {'status':'running','profile':self.profile,'registration_sha256':digest(self.registration),
            'baseline':frozen(),'provenance':provenance,'stages':{},'execution_complete':False,
            'experiment_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'source_worktree_dirty':bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()),
            'dependencies':{n:importlib.metadata.version(n) for n in ('numpy','scipy','psutil','z3-solver')}}
        self.flush()
    def accept(self, identity):
        self.deadline.remaining()
        if identity in self.cases: raise AssertionError('duplicate case aggregation rejected')
        self.cases.add(identity)
    def count_solver(self):
        self.solver_queries += 1
        if self.solver_queries > 256: raise AssertionError('solver query ceiling exceeded')
    def flush(self):
        self.report.update(elapsed_seconds=round(time.monotonic()-self.deadline.start,6),
            completed_case_ids=sorted(self.cases),solver_queries=self.solver_queries,oracle_metrics=self.oracle.metrics)
        atomic(self.work/'report.json',self.report)
    def save(self,name,value):
        status=value.pop('_status','complete')
        if status=='not_run_gate_unmet' and name not in CONDITIONAL: raise AssertionError('mandatory experiment skipped')
        record={'status':status,'data':value};self.report['stages'][name]=record
        atomic(self.work/(name+'.json'),record);self.flush()
