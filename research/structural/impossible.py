"""Registered existence queries. A concrete counterexample refutes universality."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import command_arg as _command_arg
import json
from pathlib import Path
import struct
import subprocess
import sys
import time
from research.common.exact_runtime import atomic, master_key, plain_blocks
from research.structural.witness import replay, words, reference


def query(ctx,definition,seconds):
    if ctx.solver_count>=64:raise ValueError('maximum registered solver query count reached')
    ctx.solver_count+=1
    seconds=min(seconds,ctx.deadline.remaining(),60)
    start=time.monotonic()
    try:
        result=subprocess.run([sys.executable, str(_command_arg(_REPO_ROOT / 'research/structural/solver_worker.py')), '--seconds', str(_command_arg(seconds))], input=json.dumps(definition), text=True, capture_output=True, timeout=seconds)
    except subprocess.TimeoutExpired:
        return {'query':definition,'result':'timeout','phase':'process_wall_time','seconds':time.monotonic()-start,
                'proof_checker_run':False,'question_unresolved':True}
    if result.returncode:
        return {'query':definition,'result':'unknown','reason':'worker failure: '+result.stderr[-2000:],
                'worker_returncode':result.returncode,'question_unresolved':True}
    data=json.loads(result.stdout)
    if 'query' not in data:data['query']=definition
    if data['result']=='sat':
        data['independent_replay']=replay(data['witness'],ctx.oracle)
        a,b=data['witness']['left_output'],data['witness']['right_output']
        if definition['rounds']==2:
            valid=(a[0]^b[0]) not in (0x04004801,0x6c001800,0x94006801,0xfc003800)
        else:valid=bool((a[1]^b[1])&0x001f001f)
        if not valid:raise AssertionError('solver SAT witness does not violate registered property')
    data['question_unresolved']=data['result'] in ('unknown','timeout')
    return data


def impossible(ctx):
    rounds=(2,3,4) if ctx.profile=='smoke' else (2,3,4,5,6,8)
    keys=('free_subkeys','fixed_master')
    results=[];master=master_key(0);schedule=[list(row) for row in reference.round_keys(master)]
    for r in rounds:
        for key_model in keys:
            definition={'id':f'P2-IMP-v1-r{r}-{key_model}','rounds':r,'key_model':key_model,
                        'input_difference':[1,0,0,0],'property':'output0 outside 2R four-value set' if r==2 else 'output1 difference &0x001f001f !=0',
                        'quantifiers':'exists plaintext and free same-key round subkeys' if key_model=='free_subkeys' else 'exists plaintext; one concrete SHAKE master schedule',
                        'master_key':None if key_model=='free_subkeys' else master.hex()}
            if r>=4:
                # Pin an independently observed refuting input. SAT still proves an
                # existential counterexample, never an all-keys positive theorem.
                raw=plain_blocks('model',r,800,0,32)
                interleaved=b''.join(raw[j:j+16]+bytes([raw[j]^1])+raw[j+1:j+16] for j in range(0,len(raw),16))
                output=ctx.oracle.crypt(master,r,interleaved)
                found=None
                for j in range(32):
                    if (words(output[32*j:32*j+16])[1]^words(output[32*j+16:32*j+32])[1])&0x001f001f:
                        found=words(raw[16*j:16*j+16]);break
                if found is not None:
                    definition['pinned_plaintext']=found
                    if key_model=='free_subkeys':definition['pinned_schedule']=schedule
                    definition['pin_scope']='guided concrete counterexample only; no unpinned UNSAT or probabilistic inference'
            answer=query(ctx,definition,1.0 if ctx.profile=='smoke' else 60)
            results.append(answer);ctx.accept(definition['id'])
            ctx.save('impossible',{'queries':results,'planned_queries':len(rounds)*2,'solver_queries_used':ctx.solver_count})
            print(f"{definition['id']}: {answer['result']}",flush=True)
    unresolved=sum(x['question_unresolved'] for x in results)
    return {'queries':results,'planned_queries':len(rounds)*2,'solver_queries_used':ctx.solver_count,'unresolved_queries':unresolved,
            'scope':'all UNSAT conclusions conditional on exact encoding and trusted solver; no external proof checker',
            '_status':'attempted_with_unresolved' if unresolved else 'complete'}
