"""A separate process makes the whole-query deadline enforceable."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import argparse
import hashlib
import json
from pathlib import Path
import time
import zlib
import z3


def main(args):
    started=time.monotonic()
    if args.kind=='differential':
        from research.differential.bit_bounds import Model
    elif args.kind=='linear':
        from research.linear.bit_bounds import Model
    else:
        from research.differential.exact_paths import ExactModel as Model
    model=Model(args.rounds)
    if args.kind=='exact_control':
        model.solver.add(*(x==0 for x in model.left))
        model.solver.add(*(x==(1 if i==0 else 0) for i,x in enumerate(model.right)))
    model.solver.add(z3.PbLe([(x,1) for x in model.activity],args.threshold-1))
    model.solver.set(timeout=int(args.limit*1000))
    raw=model.solver.to_smt2().encode();compressed=zlib.compress(raw,9)
    path=args.output.with_suffix('.smt2.zlib');_relocate(path).write_bytes(compressed)
    before=time.monotonic();answer=model.solver.check();solve_seconds=time.monotonic()-before
    result=str(_command_arg(answer))
    if result=='unknown' and 'timeout' in model.solver.reason_unknown():result='timeout'
    value={'result':result,'solver':'Z3 '+z3.get_version_string(),'certificate':None,
           'externally_checked':False,'solver_conditional':result=='unsat',
           'reason':model.solver.reason_unknown() if answer==z3.unknown else None,
           'raw_smt2_sha256':hashlib.sha256(raw).hexdigest(),'raw_smt2_bytes':len(raw),
           'compressed_bytes':len(compressed),'archive':path.name,
           'generation_and_serialization_seconds':before-started,'solver_seconds':solve_seconds}
    if answer==z3.sat:
        assignment=model.solver.model()
        assert all(z3.is_true(assignment.eval(c,model_completion=True)) for c in model.solver.assertions())
        value['assignment']=model.witness(assignment)
        value['satisfies_all_recorded_constraints']=True
    _relocate(args.output).write_text(json.dumps(value, indent=2) + '\n')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--kind',choices=('differential','linear','exact','exact_control'),required=True)
    p.add_argument('--rounds',type=int,required=True);p.add_argument('--threshold',type=int,required=True)
    p.add_argument('--limit',type=float,required=True);p.add_argument('--output',type=Path,required=True)
    main(p.parse_args())
