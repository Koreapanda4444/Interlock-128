"""Ground-truth verification is deliberately outside the attacker algorithm."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import hashlib
import inspect
import json
import struct
import time
from research.key_schedule.transcript_attack import filter_second_round_last_key, recover_one_round, inverse_linear, linear
from research.common.exact_runtime import master_key, plain_blocks, digest
from research.structural.witness import reference


def inputs(label,key_index,multibit,smoke):
    records=[]
    bits=range(0,32,4) if multibit else (0,)
    n=4 if smoke else (32 if multibit else 64)
    for index,bit in enumerate(bits):
        family=5001+index if multibit else 5000
        plain=plain_blocks(label,2,family,key_index,n)
        delta=(1<<bit).to_bytes(4,'little')+bytes(12)
        for offset in range(0,len(plain),16):
            p=plain[offset:offset+16];q=bytes(a^b for a,b in zip(p,delta));records.append((p,q))
    raw=b''.join(x for pair in records for x in pair)
    if len({raw[i:i+16] for i in range(0,len(raw),16)})!=len(records)*2:raise AssertionError('attack input query duplicates')
    return records,raw


def subkey(ctx):
    registration=json.loads(_relocate(ctx.root / 'research/phase2/registration/subkey.json').read_text())
    for bit in range(32):
        if inverse_linear(linear(1<<bit))!=1<<bit:raise AssertionError('attacker inverse L32 failure')
    if recover_one_round(bytes(16),bytes.fromhex('bc3f5fdced85606be7d9ad9f4bd37a1e'))!=(0x634a205d,0x9c8022bf):
        raise AssertionError('1R attack fixed KAT changed')
    controls=[]
    for key_index in ctx.keys:
        key=master_key(key_index);p=plain_blocks('model',1,5000,key_index,1)
        c=ctx.oracle.crypt(key,1,p);actual=reference.round_keys(key)[0]
        recovered=recover_one_round(p,c)
        if recovered!=(actual[0],actual[3]):raise AssertionError('1R outer subkey control failed')
        controls.append({'key_index':key_index,'recovered_bits':64,'master_key_recovered':False})
    summaries=[]
    for extension,keys in ((False,(0,8) if ctx.profile=='smoke' else range(24)),(True,(0,8) if ctx.profile=='smoke' else range(32))):
        cases=[]
        for key_index in keys:
            label='discovery' if key_index<8 else 'new-key' if key_index<24 else 'replication'
            key=master_key(key_index);records,raw=inputs(label,key_index,extension,ctx.profile=='smoke')
            output=ctx.oracle.crypt(key,2,raw)
            observations=[(p,q,output[32*i:32*i+16],output[32*i+16:32*i+32]) for i,(p,q) in enumerate(records)]
            start=time.perf_counter();result=filter_second_round_last_key(observations);offline=time.perf_counter()-start
            # Only this verification wrapper reads actual round-key truth.
            actual=reference.round_keys(key)[1][3]
            if any(((actual>>(4*j))&15) not in allowed for j,allowed in enumerate(result['nibble_candidates'])):
                raise AssertionError('attacker filter eliminated the real subkey')
            if result['recovered_second_round_k3'] is not None and result['recovered_second_round_k3']!=actual:
                raise AssertionError('attacker-only recovered word does not match actual schedule')
            case={'key_index':key_index,'sample_label':label,'result':result,'actual_target_in_candidates':True,
                  'whole_target_recovered':result['remaining_candidate_box']==1,'offline_seconds':offline,
                  'encrypt_block_queries':len(records)*2,'input_sha256':hashlib.sha256(raw).hexdigest(),
                  'output_sha256':hashlib.sha256(output).hexdigest()}
            cases.append(case);ctx.accept(f'subkey:{int(extension)}:{key_index}')
        summaries.append({'experiment':'P2-SUBKEY-v2-multiple-word0-differences' if extension else 'P2-SUBKEY-v1-fixed-difference',
                          'cases':cases,'target_words_recovered':sum(c['whole_target_recovered'] for c in cases),
                          'keys_tested':len(cases),'all_actual_targets_retained':True})
    # The API itself refuses extra hidden truth inputs.
    if tuple(inspect.signature(filter_second_round_last_key).parameters)!=('observations',):raise AssertionError('attacker interface accepts hidden truth')
    return {'registration_sha256':digest(registration),'one_round_controls':controls,'two_round_experiments':summaries,
            'master_key_recovered':False,'full_28_round_attack':False,'attacker_inputs':'only chosen plaintext/ciphertext pairs and public algorithm constants',
            'derivation':'word0-only input difference leaves word3 after1R unchanged; undo final rotations and L32 in last2R FS relation; filter16 candidates independently per nibble',
            'scope':'finite key/sample verification; no claim all keys uniquely recover with this fixed data count',
            'four_or_more_round_application':'not_run_gate_unmet: unchanged-previous-word3 premise no longer established'}
