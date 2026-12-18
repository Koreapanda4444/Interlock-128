"""Supervise one finite research process tree; no automatic resume or extension."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def completion_scope(stages, definitions):
    """A selected-stage run must not claim execution of all mandatory research."""
    required = {name for name, (_, mandatory) in definitions.items() if mandatory}
    finished = {'complete', 'attempted_with_unresolved'}
    return {
        'mandatory_attempts_executed': required.issubset(stages) and all(
            stages[name]['status'] in finished for name in required),
        'all_registered_stages_evaluated': set(stages) == set(definitions),
        'executed_stage_ids': sorted(stages),
    }


def supervise(args):
    import psutil
    from research.common.exact_runtime import atomic
    work=args.work.resolve()
    if _relocate(work).exists():raise ValueError('fresh work directory required; resume and double aggregation are unsupported')
    _relocate(work).mkdir(parents=True)
    env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    command=[sys.executable,str(_command_arg(Path(__file__).resolve())),*sys.argv[1:],'--worker']
    start=time.monotonic();peak=0;reason=None
    process=subprocess.Popen(command,env=env,start_new_session=(os.name=='posix'))
    root=psutil.Process(process.pid)
    while process.poll() is None:
        try:
            descendants=root.children(recursive=True)
            rss=sum(p.memory_info().rss for p in [psutil.Process(),root,*descendants] if p.is_running())
            peak=max(peak,rss)
            if rss>8*1024**3:reason='aggregate process-tree RSS budget exceeded'
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
        if time.monotonic()-start>args.budget_seconds:reason='total wall-time budget exceeded including model generation/aggregation'
        if reason:
            if os.name=='posix':os.killpg(process.pid,signal.SIGTERM)
            else:
                for p in root.children(recursive=True):p.terminate()
                root.terminate()
            try:process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                if os.name=='posix':os.killpg(process.pid,signal.SIGKILL)
                else:process.kill()
            break
        time.sleep(.05)
    code=process.wait()
    evidence={'wall_seconds':round(time.monotonic()-start,6),'peak_aggregate_rss_bytes':peak,'rss_sample_period_seconds':.05,
              'memory_limit_bytes':8*1024**3,'max_worker_children':1,'worker_address_space_limit_gib':3 if os.name=='posix' else None,
              'memory_enforcement':'RSS process-tree monitor plus conservative POSIX per-process virtual address limits; transient RSS sampling is not a kernel cgroup proof',
              'termination_reason':reason,'worker_returncode':code}
    atomic(work/'supervisor.json',evidence)
    if code and not reason:
        path=work/'report.json'
        report=json.loads(_relocate(path).read_text()) if _relocate(path).exists() else {}
        if report.get('status') in (None,'running'):
            report.update(status='failed',reason='worker exited before a final checkpoint',worker_returncode=code)
            atomic(path,report)
    if reason:
        p=work/'report.json';report=json.loads(_relocate(p).read_text()) if _relocate(p).exists() else {}
        report.update(status='incomplete',reason=reason);atomic(p,report)
        return 2
    return code


def worker(args):
    if os.name=='posix':
        import resource
        resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))
    from research.common.exact_runtime import Context, BudgetExceeded
    from research.experiments.pipeline import STAGES
    names=args.stages.split(',') if args.stages else list(STAGES)
    if len(set(names))!=len(names) or any(n not in STAGES for n in names):raise ValueError('select only implemented unique stage IDs')
    try:
        ctx=Context(args)
    except Exception as exc:
        from research.common.exact_runtime import atomic
        atomic(args.work/'report.json',{'status':'failed','phase':'initialization','error':str(_command_arg(exc))})
        return 1
    current=None
    def terminate(signum,frame):raise BudgetExceeded('supervisor requested termination')
    signal.signal(signal.SIGTERM,terminate)
    try:
        for current in names:
            ctx.deadline.remaining();function,required=STAGES[current]
            data=function(ctx);status=data.pop('_status','complete')
            if status=='not_run_gate_unmet' and required:raise AssertionError('mandatory stage cannot silently skip')
            ctx.save(current,data,status)
        ctx.deadline.remaining();ctx.report['status']='complete'
        ctx.report.update(completion_scope(ctx.results, STAGES))
        ctx.report['conditional_not_run']=[k for k,v in ctx.results.items() if v['status']=='not_run_gate_unmet']
    except (BudgetExceeded,subprocess.TimeoutExpired) as exc:
        ctx.report.update(status='incomplete',reason=str(_command_arg(exc)),current_stage=current)
    except Exception as exc:
        ctx.report.update(status='failed',error={'type':type(exc).__name__,'message':str(_command_arg(exc))},current_stage=current)
    ctx.flush();print(json.dumps({'status':ctx.report['status'],'stages':{k:v['status'] for k,v in ctx.results.items()},'elapsed_seconds':ctx.report['elapsed_seconds']}),flush=True)
    return {'complete':0,'incomplete':2,'failed':1}[ctx.report['status']]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=_REPO_ROOT);p.add_argument('--driver',type=Path,required=True)
    p.add_argument('--work',type=Path,required=True);p.add_argument('--profile',choices=['smoke','full'],default='smoke')
    p.add_argument('--budget-seconds',type=float);p.add_argument('--stages',default='');p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=p.parse_args()
    if args.budget_seconds is None:args.budget_seconds=120 if args.profile=='smoke' else 14400
    if not 0<=args.budget_seconds<=(120 if args.profile=='smoke' else 14400):p.error('budget exceeds registered profile limit')
    raise SystemExit(worker(args) if args.worker else supervise(args))
