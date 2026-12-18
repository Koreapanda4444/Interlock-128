"""Exercise complete smoke, selected-stage scope, and an exhausted total budget."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--driver',type=Path,required=True);p.add_argument('--parent',type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=args.parent,prefix='phase3-control-') as temp:
        for name,options,code in (
            ('smoke',['--profile','smoke'],0),
            ('partial',['--profile','full','--stages','foundation','--budget-seconds','10'],0),
            ('exhausted',['--profile','smoke','--budget-seconds','0'],2)):
            work=Path(temp)/name
            result=subprocess.run([sys.executable, str(_command_arg(_REPO_ROOT / 'research/experiments/structure_suite.py')), '--driver', str(_command_arg(args.driver)), '--work', str(_command_arg(work)), *options], capture_output=True, text=True, timeout=125)
            assert result.returncode==code,(result.stdout,result.stderr)
            report=json.loads(_relocate(work / 'report.json').read_text())
            assert not report.get('execution_complete',False)
            if name=='smoke':assert report['registered_smoke_complete'] and len(report['stages'])==17
            if name=='partial':assert report['status']=='complete' and len(report['stages'])==1
            if name=='exhausted':assert report['status']=='incomplete'
    print(json.dumps({'status':'passed','smoke_partial_and_budget0':True}))
