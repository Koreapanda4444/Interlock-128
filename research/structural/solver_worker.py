"""Single bounded exact QF_BV query; emits reproducible SMT and witness evidence."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import command_arg as _command_arg
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import struct
import time
import zlib
import z3
from research.structural import bitvectors as model


def solve(query, seconds):
    start=time.monotonic()
    if os.name=='posix':
        import resource
        resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
    rounds=query['rounds'];free=query['key_model']=='free_subkeys'
    master=bytes.fromhex(query['master_key']) if not free else None
    p,keys,left,right=model.paired(rounds,[1,0,0,0],master)
    solver=z3.Solver()
    if rounds==2:
        difference=left[0]^right[0]
        solver.add(z3.And(*(difference!=model.constant(v) for v in (0x04004801,0x6c001800,0x94006801,0xfc003800))))
    else:solver.add(((left[1]^right[1])&model.constant(0x001f001f))!=0)
    if 'pinned_plaintext' in query:
        solver.add(*(x==model.constant(v) for x,v in zip(p,query['pinned_plaintext'])))
    if 'pinned_schedule' in query:
        if not free:raise ValueError('only a free-key query accepts a schedule pin')
        solver.add(*(keys[r][j]==model.constant(query['pinned_schedule'][r][j]) for r in range(rounds) for j in range(4)))
    smt=solver.to_smt2().encode()
    remaining=seconds-(time.monotonic()-start)
    if remaining<=0:return {'result':'timeout','phase':'model_generation','seconds':time.monotonic()-start}
    solver.set(timeout=max(1,int(remaining*1000)))
    answer=solver.check()
    report={'result':str(_command_arg(answer)),'z3_version':z3.get_version_string(),'seconds':time.monotonic()-start,
            'query':query,'smt2_sha256':hashlib.sha256(smt).hexdigest(),'smt2_zlib_base64':base64.b64encode(zlib.compress(smt,9)).decode(),
            'smt2_bytes':len(smt),'proof_checker_run':False,'unsat_proof_certificate':'not generated; solver result only',
            'statistics':{k:str(_command_arg(v)) for k,v in solver.statistics()}}
    if answer==z3.unknown:
        report['reason']=solver.reason_unknown()
        if 'timeout' in report['reason'].lower():report['result']='timeout'
    if answer==z3.sat:
        assignment=solver.model()
        p0=[assignment.eval(x,model_completion=True).as_long() for x in p];p1=p0.copy();p1[0]^=1
        if free:
            schedule=[[assignment.eval(x,model_completion=True).as_long() for x in row] for row in keys]
            schedule += query.get('pinned_schedule',[[0,0,0,0] for _ in range(28)])[rounds:]
        else:schedule=[list(row) for row in model.schedule_from_master(master)]
        report['witness']={'rounds':rounds,'key_model':query['key_model'],'master_key':query.get('master_key'),
            'schedule':schedule,'plaintext':p0,'paired_plaintext':p1,'input_difference':[1,0,0,0],
            'left_output':[assignment.eval(x,model_completion=True).as_long() for x in left],
            'right_output':[assignment.eval(x,model_completion=True).as_long() for x in right]}
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seconds',type=float,required=True)
    args=p.parse_args()
    try: result=solve(json.load(__import__('sys').stdin),args.seconds)
    except (MemoryError,z3.Z3Exception) as exc:result={'result':'unknown','reason':str(_command_arg(exc)),'resource_limit_not_unsat':True}
    print(json.dumps(result,sort_keys=True),flush=True)
