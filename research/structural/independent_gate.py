"""Conditional new-key28R replication with every block independently recomputed."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import hashlib
import json
from research.common.exact_runtime import digest, master_key, plain_blocks
from research.structural.full_round_gate import observe
from research.common.exact_statistics import holm, pvalues, power, wilson
from research.structural.witness import reference


def scalar_count(family,candidate,raw,output):
    count=0
    if family=='differential':
        event=candidate['event']
        mask=int(event.get('mask_hex') or '0',16)
        for offset in range(0,len(output),32):
            value=int.from_bytes(output[offset:offset+16],'little')^int.from_bytes(output[offset+16:offset+32],'little')
            if event['kind']=='bit_one':count+=bool(value&mask)
            elif event['kind']=='masked_zero':count+=(value&mask)==0
            else:count+=(value&0xffffffff) in event['values']
    elif family=='linear':
        mask=candidate['mask'];ib=1<<mask['input_bit'];ob=1<<mask['output_bit']
        for offset in range(0,len(raw),16):
            count+=bool(int.from_bytes(raw[offset:offset+16],'little')&ib)==bool(int.from_bytes(output[offset:offset+16],'little')&ob)
    else:raise ValueError('unsupported full-round family')
    return count


def independent_full(ctx):
    previous=ctx.load('full_round')
    if previous['full_round_hypotheses_executed']==0:
        return {'_status':'not_run_gate_unmet','reason':'no grounded registered28R hypothesis; independent28R claim validation not entered',
                'independent_full_round_tests_executed':0,'missing_is_not_negative_evidence':True}
    definitions=previous['frozen_definitions']
    if digest(definitions)!=previous['frozen_sha256']:raise AssertionError('28R candidate definitions changed')
    registry=json.loads(_relocate(ctx.root / 'research/phase2/registration/full_round.json').read_text())
    n=64 if ctx.profile=='smoke' else registry['independent_n']
    keys=registry['independent_keys'];family_size=len(definitions)*len(keys)
    selected={r['source_id']:r['candidate'] for r in previous['rows']}
    plans={d['id']:power(n,selected[d['source_id']]['event']['p0'],.02,family_size) for d in definitions}
    confirmatory=ctx.profile=='full' and all(p['adequate'] for p in plans.values())
    if ctx.profile=='full' and not confirmatory:raise AssertionError('full-round independent validation power insufficient before results')
    rows=[];seen=set()
    for index,definition in enumerate(definitions):
        candidate=selected[definition['source_id']]
        for key_index in keys:
            count,raw,cipher=observe(ctx,candidate,definition['family'],key_index,n,'replication',6000+index)
            unique={raw[i:i+16] for i in range(0,len(raw),16)}
            if unique&seen:raise AssertionError('independent28R plaintext cohort overlap')
            seen|=unique
            schedule=reference.round_keys(master_key(key_index));parts=[]
            for offset in range(0,len(raw),16):
                if offset%4096==0:ctx.deadline.remaining()
                parts.append(reference.encrypt_prefix(raw[offset:offset+16],schedule,28))
            independent=b''.join(parts)
            if independent!=cipher or scalar_count(definition['family'],candidate,raw,independent)!=count:
                raise AssertionError('independent full28R implementation or predicate disagreement')
            row={'hypothesis':definition['id'],'key_index':key_index,'n':n,'count':count,'p0':candidate['event']['p0'],
                 'raw_p':float(pvalues(count,n,candidate['event']['p0'])),'wilson95':wilson(count,n),
                 'independent_Python_blocks':len(raw)//16,'input_sha256':hashlib.sha256(raw).hexdigest(),
                 'output_sha256':hashlib.sha256(cipher).hexdigest()}
            rows.append(row);ctx.accept(f'independent28:{index}:{key_index}')
    for row,p in zip(rows,holm([r['raw_p'] for r in rows])):row['holm_p']=p
    return {'cohorts':rows,'registered_family':family_size,'power_plans_before_results':plans,
            'confirmatory':confirmatory,'independent_full_round_tests_executed':len(definitions),
            'all_observed_blocks_recomputed_independently':True,'full_round_security_proof':False}
