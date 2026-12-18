"""Fixed finite differential family, all keys/events retained before selection."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import hashlib
import json
import os
from pathlib import Path
import numpy as np
from research.common.exact_runtime import digest, master_key, plain_blocks
from research.differential.events import differences, events, verify_registration, TWO
from research.common.exact_statistics import pvalues, holm


def binding(ctx):
    paths=['research/phase2/'+n for n in ('common.py','oracle.py','families.py','differential.py','stats_tools.py','registration/protocol.json','registration/differential.json')]
    return digest({'files': {p: hashlib.sha256(_relocate(ctx.root / p).read_bytes()).hexdigest() for p in paths}, 'driver': hashlib.sha256(_relocate(ctx.args.driver).read_bytes()).hexdigest()})


def pairs(raw,difference):
    plain=np.frombuffer(raw,dtype=np.uint8).reshape(-1,16)
    delta=np.frombuffer(bytes.fromhex(difference['hex']),dtype=np.uint8)
    twin=plain^delta
    combined=np.empty((len(plain)*2,16),dtype=np.uint8);combined[0::2]=plain;combined[1::2]=twin
    joined=combined.tobytes()
    if len({joined[i:i+16] for i in range(0,len(joined),16)})!=len(combined):
        raise AssertionError('overlapping chosen-plaintext pairs; dependence model would change')
    return joined


def output_differences(raw):
    outputs=np.frombuffer(raw,dtype=np.uint8).reshape(-1,16)
    if len(outputs)%2:raise ValueError('incomplete output pair')
    delta=outputs[0::2]^outputs[1::2]
    if np.any(~np.any(delta,axis=1)):raise AssertionError('distinct inputs collided under a permutation')
    return delta


def counts(delta):
    n=len(delta)
    bits=np.unpackbits(delta,axis=1,bitorder='little')
    words=np.frombuffer(delta.tobytes(),dtype='<u4').reshape(n,4)
    return np.concatenate((bits.sum(axis=0),
        (~bits.reshape(n,32,4).any(axis=2)).sum(axis=0),(words==0).sum(axis=0),
        np.array([np.count_nonzero((words[:,1]&0x001f001f)==0),np.count_nonzero(np.isin(words[:,0],TWO))]))).astype(np.int64)


def event_values(delta,event):
    if event['kind']=='word0_set':
        word=np.frombuffer(delta.tobytes(),dtype='<u4').reshape(len(delta),4)[:,0]
        return np.isin(word,event['values'])
    mask=int(event['mask_hex'],16).to_bytes(16,'little')
    active=np.any(delta&np.frombuffer(mask,dtype=np.uint8),axis=1)
    return active if event['kind']=='bit_one' else ~active


def discovery(ctx):
    registration_hash=verify_registration(ctx.root)
    family=differences()
    if ctx.profile=='smoke':family=[family[i] for i in (0,31,63,95,127,128,129,130,131,132,133)]
    predicates=events();n=ctx.samples
    rows=[];raw_path=ctx.work/'differential-counts.jsonl'
    planned=len(ctx.rounds)*len(ctx.keys)*len(family)
    with _relocate(raw_path).open('w', encoding='utf-8') as handle:
        for rounds in ctx.rounds:
            for key_index in ctx.keys:
                key=master_key(key_index)
                for difference in family:
                    plain=plain_blocks('discovery',rounds,1000+difference['id'],key_index,n)
                    pair_input=pairs(plain,difference)
                    delta=output_differences(ctx.oracle.crypt(key,rounds,pair_input))
                    row={'rounds':rounds,'key_index':key_index,'difference_id':difference['id'],'n':n,
                         'counts':counts(delta).tolist(),'input_sha256':hashlib.sha256(pair_input).hexdigest()}
                    rows.append(row);handle.write(json.dumps(row,separators=(',',':'))+'\n')
                    ctx.accept(f'diff:{rounds}:{key_index}:{difference["id"]}')
                handle.flush();os.fsync(handle.fileno())
                ctx.save('differential',{'completed_rows':len(rows),'planned_rows':planned},'running')
                print(f'differential {rounds}R key{key_index}: {len(rows)}/{planned} rows',flush=True)
    matrix=np.asarray([r['counts'] for r in rows],dtype=np.int64)
    probabilities=np.asarray([e['p0'] for e in predicates])
    ps=pvalues(matrix,n,probabilities)
    adjusted=np.asarray(holm(ps.ravel())).reshape(ps.shape)
    selected=[]
    for rounds in ctx.rounds:
        indexes=[i for i,row in enumerate(rows) if row['rounds']==rounds]
        flat=int(np.argmin(ps[indexes]));row_offset,event_id=divmod(flat,len(predicates));index=indexes[row_offset]
        row=rows[index]
        selected.append({'rounds':rounds,'discovery_key':row['key_index'],'difference':differences()[row['difference_id']],
                         'event':predicates[event_id],'count':row['counts'][event_id],'n':n,
                         'raw_p':float(ps[index,event_id]),'discovery_holm_p':float(adjusted[index,event_id]),
                         'input_sha256':row['input_sha256']})
    if ctx.profile=='full' and matrix.size!=711808:raise AssertionError('registered full hypothesis family truncated')
    return {'profile':ctx.profile,'registration_sha256':registration_hash,'generator_binding':binding(ctx),
            'completed_rows':len(rows),'planned_rows':planned,'hypotheses':int(matrix.size),'pairs':len(rows)*n,
            'familywise_holm_rejections':int(np.count_nonzero(adjusted<=.05)),
            'selected_candidates':selected,'selected_sha256':digest(selected),'raw_count_file':str(_command_arg(raw_path)),
            'raw_count_sha256':hashlib.sha256(_relocate(raw_path).read_bytes()).hexdigest(),
            'frozen_before_validation':True,'discovery_is_exploratory':True,
            'all_keys_and_events_included':True,'minimum_effect_planned_for_confirmation':.02}
