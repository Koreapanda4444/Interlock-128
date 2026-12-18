"""Select an existing experiment without changing its registered inputs or budget."""
import json
from pathlib import Path
import runpy
import sys


def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    registry=json.loads(Path(__file__).with_name('experiments').joinpath('registry.json').read_text())
    if not args or args[0] in ('list','--help','-h'):
        print('Usage: python -m research list | verify | locate ORIGINAL_PATH | run EXPERIMENT [original options]')
        for name,module in registry.items():print(name+'  '+module)
        return 0
    if args[0]=='locate':
        from research.common.layout import catalog
        if len(args) != 2:
            raise SystemExit('locate requires one original repository path')
        row = next((row for row in catalog()['records'] if row['path'] == args[1]), None)
        if row is None:
            raise SystemExit('original path is absent from the evidence catalog')
        print(json.dumps(row, sort_keys=True))
        return 0
    if args[0]=='verify':
        from research.common.layout import verify
        print(json.dumps(verify(),sort_keys=True));return 0
    if len(args)<2 or args[0]!='run' or args[1] not in registry:
        raise SystemExit('unknown experiment; use python -m research list')
    module=registry[args[1]]
    sys.argv=[module,*args[2:]]
    if len(sys.argv)>1 and sys.argv[1]=='--':del sys.argv[1]
    runpy.run_module(module,run_name='__main__')
    return 0

if __name__=='__main__':raise SystemExit(main())
