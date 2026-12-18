"""Tie every claimed schedule/target to actual concrete SHAKE master keys."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import command_arg as _command_arg
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
from research.evidence.verify_baseline import verify
from research.common.exact_runtime import master_key, plain_blocks
from research.structural.bitvectors import schedule_from_master
from research.structural.witness import block, reference


def master_schedules(ctx):
    legacy=ctx.args.driver.resolve().with_name('prefix_runner.exe' if sys.platform=='win32' else 'prefix_runner')
    schedules=[]
    for index in range(32):
        key=master_key(index);schedule=schedule_from_master(key)
        if schedule!=reference.round_keys(key):raise AssertionError('independent expansion interpretation differs')
        raw=struct.pack('<112I',*(v for row in schedule for v in row))
        answer=subprocess.run([str(_command_arg(legacy))],input=f'keys 28 {key.hex()} {bytes(16).hex()}\n',text=True,
                              capture_output=True,check=True,timeout=ctx.deadline.remaining())
        if bytes.fromhex(answer.stdout.strip())!=raw:raise AssertionError('actual C expanded112words mismatch')
        for rounds in (1,2,3,4,5,6,8,28):
            plain=plain_blocks('model',rounds,900,index,1)
            if ctx.oracle.crypt(key,rounds,plain)!=ctx.oracle.crypt(raw,rounds,plain,free=True):
                raise AssertionError('actual master/free equivalent schedule mismatch')
        schedules.append({'key_index':index,'schedule448_sha256':hashlib.sha256(raw).hexdigest()});ctx.accept(f'master-schedule:{index}')
    realized=[]
    for q in ctx.load('impossible')['queries']:
        if q['result']!='sat':continue
        w=q['witness'];expected=reference.round_keys(master_key(0))
        if w['schedule']!=[list(row) for row in expected]:raise AssertionError('grounded SAT schedule not realized by registered master0')
        raw=block(w['plaintext'])+block(w['paired_plaintext'])
        output=ctx.oracle.crypt(master_key(0),w['rounds'],raw)
        if output!=block(w['left_output'])+block(w['right_output']):raise AssertionError('SAT witness failed actual SHAKE realization')
        realized.append({'query_id':q['query']['id'],'original_key_model':w['key_model'],'concrete_master_index':0,
                         'all112_words_realized':True,'scope':'this extracted witness, not every free-key solution'})
    subkey=ctx.load('subkey');target_checks=0
    for experiment in subkey['two_round_experiments']:
        for case in experiment['cases']:
            target=reference.round_keys(master_key(case['key_index']))[1][3]
            result=case['result']
            if any(((target>>(4*j))&15) not in c for j,c in enumerate(result['nibble_candidates'])):raise AssertionError('subkey truth not from actual SHAKE master')
            if result['recovered_second_round_k3'] is not None and result['recovered_second_round_k3']!=target:raise AssertionError('realized target word mismatch')
            target_checks+=1
    return {'status':'complete','actual_master_schedules':schedules,'legacy_C_schedule_requests':32,
            'matched_prefixes_per_key':[1,2,3,4,5,6,8,28],'SAT_witnesses_concretely_realized':realized,
            'subkey_case_targets_rechecked':target_checks,'protected_baseline':verify(ctx.root),
            'symbolic_SHAKE_model':False,'independent_SHAKE_provider_claim':False,
            'scope':'concrete actual master schedule realization; no related-master-key model or SHAKE inversion'}
