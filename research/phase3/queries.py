"""Isolate model generation, serialization and solving under a wall deadline."""
import json
from pathlib import Path
import subprocess
import sys
import time


def query(ctx,kind,rounds,threshold):
    ctx.count_solver();folder=ctx.work/'queries';folder.mkdir(exist_ok=True)
    output=folder/f'{kind}-r{rounds}-t{threshold}.json'
    limit=.2 if ctx.profile=='smoke' and kind!='exact_control' else ctx.registration['limits']['solver_seconds']
    command=[sys.executable,str(Path(__file__).with_name('query_worker.py')),'--kind',kind,
             '--rounds',str(rounds),'--threshold',str(threshold),'--limit',str(limit),'--output',str(output)]
    start=time.monotonic()
    try:
        result=subprocess.run(command,capture_output=True,text=True,timeout=min(90,ctx.deadline.remaining()))
        if result.returncode:raise RuntimeError('query generation/solver failed: '+result.stderr[-2000:])
        value=json.loads(output.read_text())
    except subprocess.TimeoutExpired:
        value={'result':'timeout','reason':'whole query, including generation, hit wall limit',
               'certificate':None,'externally_checked':False}
    value.update(kind=kind,rounds=rounds,threshold=threshold,wall_seconds=time.monotonic()-start,
                 solver_limit_seconds=limit,query_wall_ceiling_seconds=90,
                 quantification='pinned plaintext0 and1, concrete SHAKE master0' if kind=='exact_control' else 'two plaintexts, concrete SHAKE master0' if kind=='exact' else 'nonzero128-bit input and all free same-key schedules',
                 actual_upper_bound=None)
    ctx.accept(f'{kind}-query:{rounds}:{threshold}')
    return value
