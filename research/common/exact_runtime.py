"""Framed streams, immutable registrations, full recursive provenance and deadlines."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import time
from research.common.oracle import BatchOracle
from research.evidence.verify_baseline import verify, BASE

ROOT=_REPO_ROOT
LABELS=('key','discovery','same-key','new-key','replication','integral','boomerang','model')
DOMAIN=b'Interlock-128/phase2/v1.1\0'
SEED=20261118


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def atomic(path, value):
    path=Path(path);_relocate(path.parent).mkdir(parents=True, exist_ok=True)
    temporary=path.with_suffix(path.suffix+'.tmp')
    with _relocate(temporary).open('w', encoding='utf-8') as handle:
        json.dump(value,handle,indent=2,sort_keys=True,allow_nan=False);handle.write('\n');handle.flush();os.fsync(handle.fileno())
    os.replace(temporary,path)


def stream(label, rounds, family, key_index, count, replicate=0):
    if label not in LABELS or count<0 or any(not 0<=x<2**32 for x in (rounds,family,key_index,replicate)):
        raise ValueError('invalid stream domain/field/count')
    data=DOMAIN+label.encode('ascii')+b'\0'+struct.pack('<5I',SEED,rounds,family,key_index,replicate)
    return hashlib.shake_256(data).digest(count)


def master_key(index): return stream('key',0,0,index,32)


def plain_blocks(label,rounds,family,key_index,n,replicate=0):
    raw=stream(label,rounds,family,key_index,n*16,replicate)
    if len({raw[j:j+16] for j in range(0,len(raw),16)})!=n:
        raise AssertionError('duplicate plaintext in registered stream')
    return raw


class BudgetExceeded(Exception): pass


class Deadline:
    def __init__(self, seconds):
        if seconds<0 or seconds>14400:raise ValueError('execution budget outside 0..14400')
        self.start=time.monotonic();self.end=self.start+seconds
    def remaining(self):
        remaining=self.end-time.monotonic()
        if remaining<=0:raise BudgetExceeded('registered wall-time budget exhausted')
        return remaining


def provenance(root,driver):
    root=Path(root);paths=set()
    for directory in ('research','src','include','cmake','tests'):
        for p in (root / directory).rglob('*'):
            rel=p.relative_to(root).as_posix()
            if _relocate(p).is_file() and p.suffix in ('.c','.h','.py','.json','.cmake','.in','.txt') and '/results/' not in rel:
                paths.add(rel)
    paths.update(('CMakeLists.txt','docs/spec_ko.md','docs/phase2/protocol_ko.md'))
    files={p:hashlib.sha256(_relocate(root / p).read_bytes()).hexdigest() for p in sorted(paths)}
    cache={}
    cache_file=Path(driver).parent/'CMakeCache.txt'
    if _relocate(cache_file).exists():
        for line in _relocate(cache_file).read_text().splitlines():
            if ':' in line and '=' in line and not line.startswith(('#','//')):
                k,v=line.split('=',1);k=k.split(':')[0]
                if k in ('CMAKE_C_COMPILER','CMAKE_C_FLAGS','CMAKE_C_FLAGS_RELEASE','CMAKE_BUILD_TYPE','CRYPTO_ENABLE_SANITIZERS','CMAKE_GENERATOR'):cache[k]=v
    return {'source_sha256':files,'source_manifest_sha256':digest(files),'binary_sha256':hashlib.sha256(_relocate(Path(driver)).read_bytes()).hexdigest(),
            'baseline_commit':BASE,'normative_spec_sha256':files['docs/spec_ko.md'],'build_cache':cache,
            'host':platform.platform(),'python':platform.python_version()}


class Context:
    def __init__(self,args):
        self.args=args;self.root=args.source.resolve();self.work=args.work.resolve();self.profile=args.profile
        _relocate(self.work).mkdir(parents=True, exist_ok=True)
        self.deadline=Deadline(args.budget_seconds)
        self.registration=json.loads(_relocate(self.root / 'research/phase2/registration/protocol.json').read_text())
        self.registration_hash=digest(self.registration)
        self.oracle=BatchOracle(args.driver,self.deadline)
        self.results={};self.completed_ids=set();self.solver_count=0
        self.report={'status':'running','profile':self.profile,'registration_sha256':self.registration_hash,
                     'registration':self.registration,'provenance':provenance(self.root,args.driver),'baseline':verify(self.root),
                     'stages':self.results,'claims':'only evidence-specific claims; no 28R security approval','oracle_metrics':self.oracle.metrics}
        self.flush()
    def flush(self):
        self.report['elapsed_seconds']=round(time.monotonic()-self.deadline.start,6)
        self.report['completed_case_ids']=sorted(self.completed_ids)
        atomic(self.work/'report.json',self.report)
    def accept(self,case_id):
        self.deadline.remaining()
        if case_id in self.completed_ids:raise ValueError('duplicate case ID refused: '+case_id)
        self.completed_ids.add(case_id)
    def save(self,name,data,status='complete'):
        self.results[name]={'status':status,'data':data}
        atomic(self.work/(name+'.json'),self.results[name]);self.flush()
    def load(self,name):
        if name in self.results:return self.results[name]['data']
        path=self.work/(name+'.json')
        if not _relocate(path).exists():raise ValueError('required prior stage unavailable: '+name)
        data=json.loads(_relocate(path).read_text())
        if data['status'] not in ('complete','attempted_with_unresolved','not_run_gate_unmet'):raise ValueError('prior stage incomplete: '+name)
        self.results[name]=data
        return data['data']
    @property
    def rounds(self):return (4,8) if self.profile=='smoke' else (4,5,6,8)
    @property
    def keys(self):return (0,1) if self.profile=='smoke' else tuple(range(8))
    @property
    def new_keys(self):return (8,9) if self.profile=='smoke' else tuple(range(8,24))
    @property
    def samples(self):return 32 if self.profile=='smoke' else 1024
    @property
    def validation_samples(self):return 64 if self.profile=='smoke' else 16384
