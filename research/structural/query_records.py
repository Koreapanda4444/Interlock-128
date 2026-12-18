"""Isolate model generation, serialization and solving under a wall deadline."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import json
from pathlib import Path
import subprocess
import sys
import time


def query(ctx,kind,rounds,threshold):
    ctx.count_solver();folder=ctx.work/'queries';_relocate(folder).mkdir(exist_ok=True)
    output=folder/f'{kind}-r{rounds}-t{threshold}.json'
    limit=.2 if ctx.profile=='smoke' and kind!='exact_control' else ctx.registration['limits']['solver_seconds']
    command=[sys.executable,str(_command_arg(_REPO_ROOT / 'research/structural/query_worker.py')),'--kind',kind,
             '--rounds',str(_command_arg(rounds)),'--threshold',str(_command_arg(threshold)),'--limit',str(_command_arg(limit)),'--output',str(_command_arg(output))]
    start=time.monotonic()
    try:
        result=subprocess.run(command,capture_output=True,text=True,timeout=min(90,ctx.deadline.remaining()))
        if result.returncode:raise RuntimeError('query generation/solver failed: '+result.stderr[-2000:])
        value=json.loads(_relocate(output).read_text())
    except subprocess.TimeoutExpired:
        value={'result':'timeout','reason':'whole query, including generation, hit wall limit',
               'certificate':None,'externally_checked':False}
    value.update(kind=kind,rounds=rounds,threshold=threshold,wall_seconds=time.monotonic()-start,
                 solver_limit_seconds=limit,query_wall_ceiling_seconds=90,
                 quantification='pinned plaintext0 and1, concrete SHAKE master0' if kind=='exact_control' else 'two plaintexts, concrete SHAKE master0' if kind=='exact' else 'nonzero128-bit input and all free same-key schedules',
                 actual_upper_bound=None)
    ctx.accept(f'{kind}-query:{rounds}:{threshold}')
    return value
