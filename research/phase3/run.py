"""Budgeted structural campaign; fresh outputs, no automatic resumption."""
import argparse
import importlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def worker(args):
    if os.name=='posix':
        import resource
        resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))
    from runtime import Context,STAGES,atomic
    current=None;ctx=None
    try:
        ctx=Context(args)
        names=args.stages.split(',') if args.stages else list(STAGES)
        if len(set(names))!=len(names) or any(n not in STAGES for n in names): raise ValueError('unknown/duplicate stage')
        def stop(signum,frame): raise TimeoutError('supervisor termination')
        signal.signal(signal.SIGTERM,stop)
        for current in names:
            ctx.deadline.remaining();module,function=STAGES[current]
            if not Path(__file__).with_name(module+'.py').exists(): raise ImportError('registered stage unimplemented: '+current)
            value=getattr(importlib.import_module(module),function)(ctx);ctx.save(current,value)
        ctx.report['status']='complete'
        ctx.report['selected_stages_complete']=True
        ctx.report['execution_complete']=args.profile=='full' and set(names)==set(STAGES)
        ctx.report['registered_smoke_complete']=args.profile=='smoke' and set(names)==set(STAGES)
        ctx.report['conditional_not_run']=[n for n,v in ctx.report['stages'].items() if v['status']=='not_run_gate_unmet']
    except Exception as exc:
        status='incomplete' if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired,MemoryError)) else 'blocked' if isinstance(exc,(ImportError,FileNotFoundError)) else 'failed'
        if ctx:
            ctx.report.update(status=status,error={'stage':current,'type':type(exc).__name__,'message':str(exc)})
        else:
            atomic(args.work/'report.json',{'status':status,'error':str(exc)})
            return 1
    ctx.flush()
    print(json.dumps({'status':ctx.report['status'],'stages':{n:v['status'] for n,v in ctx.report['stages'].items()},'seconds':ctx.report['elapsed_seconds']}),flush=True)
    return 0 if ctx.report['status']=='complete' else 2


def supervise(args):
    import psutil
    from runtime import atomic
    if args.work.exists(): raise ValueError('fresh work directory required; checkpoints are not resume files')
    args.work.mkdir(parents=True);start=time.monotonic();peak=0;reason=None
    env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),*sys.argv[1:],'--worker'],
                           env=env,start_new_session=os.name=='posix')
    root=psutil.Process(child.pid)
    while child.poll() is None:
        try: peak=max(peak,sum(p.memory_info().rss for p in [psutil.Process(),root,*root.children(recursive=True)] if p.is_running()))
        except (psutil.NoSuchProcess,psutil.AccessDenied): pass
        if peak>8*1024**3: reason='aggregate RSS ceiling exceeded'
        if time.monotonic()-start>args.budget_seconds: reason='total elapsed deadline exceeded'
        if reason:
            if os.name=='posix': os.killpg(child.pid,signal.SIGTERM)
            else:
                for p in root.children(recursive=True):p.terminate()
                root.terminate()
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                if os.name=='posix':os.killpg(child.pid,signal.SIGKILL)
                else:child.kill()
            break
        time.sleep(.05)
    code=child.wait();atomic(args.work/'supervisor.json',{'wall_seconds':time.monotonic()-start,
        'peak_process_tree_rss':peak,'memory_limit_bytes':8*1024**3,'sample_period_seconds':.05,
        'memory_enforcement':'sampled process-tree RSS; POSIX per-worker3GiB AS; not a cgroup instantaneous-memory proof',
        'actual_workers':1,'termination_reason':reason,'returncode':code})
    path=args.work/'report.json';report=json.loads(path.read_text()) if path.exists() else {}
    if reason or report.get('status') in (None,'running'):
        report.update(status='incomplete' if reason else 'failed',execution_complete=False,error=reason or 'worker exited without final checkpoint');atomic(path,report)
    return 2 if reason else code


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--driver',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
    p.add_argument('--profile',choices=('smoke','full'),default='smoke');p.add_argument('--stages',default='')
    p.add_argument('--budget-seconds',type=float);p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=p.parse_args();limit=120 if args.profile=='smoke' else 21600
    if args.budget_seconds is None:args.budget_seconds=limit
    if not 0<=args.budget_seconds<=limit:p.error('budget exceeds registered ceiling')
    raise SystemExit(worker(args) if args.worker else supervise(args))
