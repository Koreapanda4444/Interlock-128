"""Registered linear masks with per-key signed correlations and no pooling."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import hashlib
import json
import numpy as np
from research.common.exact_runtime import digest, master_key, plain_blocks
from research.common.exact_statistics import correlation, holm, pvalues


def masks():
    return [{'id':3*i+j,'input_bit':i,'output_bit':(i+shift)%128,'output_rotation':shift}
            for i in range(128) for j,shift in enumerate((0,13,26))]


def registration():
    return {'id':'P2-LIN-v1','revision':1,'rounds':[4,5,6,8],'keys':list(range(8)),
            'masks':masks(),'discovery_n':1024,'hypotheses':12288,'family_id':2000,
            'count_definition':'agreements: input parity XOR output parity ==0; rho=(2*count-n)/n',
            'selection':'minimum raw two-sided p per round; ties key,mask_id; no cross-key sign requirement',
            'A_n':16384,'B_keys':list(range(8,24)),'B_n':16384,'A_family':4,'B_family':64,
            'replication_family':32,'minimum_abs_rho':.04,'null_p':.5}


def binding(ctx):
    paths=['research/phase2/'+n for n in ('common.py','oracle.py','linear.py','stats_tools.py','registration/protocol.json','registration/linear.json')]
    return digest({'files': {p: hashlib.sha256(_relocate(ctx.root / p).read_bytes()).hexdigest() for p in paths}, 'driver': hashlib.sha256(_relocate(ctx.args.driver).read_bytes()).hexdigest()})


def agreements(plain,cipher,definitions):
    p=np.unpackbits(np.frombuffer(plain,dtype=np.uint8).reshape(-1,16),axis=1,bitorder='little')
    c=np.unpackbits(np.frombuffer(cipher,dtype=np.uint8).reshape(-1,16),axis=1,bitorder='little')
    return np.count_nonzero(p[:,[m['input_bit'] for m in definitions]]==c[:,[m['output_bit'] for m in definitions]],axis=0).astype(np.int64)


def linear(ctx):
    recorded=json.loads(_relocate(ctx.root / 'research/phase2/registration/linear.json').read_text())
    if recorded!=registration():raise AssertionError('linear registration changed')
    definitions=masks() if ctx.profile=='full' else masks()[:24]
    n=ctx.samples;rows=[];raw=ctx.work/'linear-counts.jsonl'
    with _relocate(raw).open('w') as handle:
        for rounds in ctx.rounds:
            for key_index in ctx.keys:
                plain=plain_blocks('discovery',rounds,2000,key_index,n)
                cipher=ctx.oracle.crypt(master_key(key_index),rounds,plain)
                count=agreements(plain,cipher,definitions)
                row={'rounds':rounds,'key_index':key_index,'n':n,'counts':count.tolist(),
                     'input_sha256':hashlib.sha256(plain).hexdigest(),'output_sha256':hashlib.sha256(cipher).hexdigest()}
                rows.append(row);handle.write(json.dumps(row,separators=(',',':'))+'\n')
                ctx.accept(f'linear:{rounds}:{key_index}')
    counts=np.asarray([r['counts'] for r in rows],dtype=np.int64)
    ps=pvalues(counts,n,.5);adjusted=np.asarray(holm(ps.ravel())).reshape(ps.shape)
    if ctx.profile=='full' and counts.size!=12288:raise AssertionError('linear family incomplete')
    selected=[];per_key=[]
    for rounds in ctx.rounds:
        indexes=[i for i,r in enumerate(rows) if r['rounds']==rounds]
        flat=int(np.argmin(ps[indexes]));offset,mask_index=divmod(flat,len(definitions));index=indexes[offset]
        row=rows[index];mask=definitions[mask_index]
        selected.append({'rounds':rounds,'discovery_key':row['key_index'],'mask':mask,'event':{'p0':.5,'kind':'linear_agreement'},
                         'count':row['counts'][mask_index],'n':n,'raw_p':float(ps[index,mask_index]),
                         'discovery_holm_p':float(adjusted[index,mask_index]),'input_sha256':row['input_sha256'],
                         'correlation':correlation(row['counts'][mask_index],n)})
        per_key.append({'rounds':rounds,'mask':mask,'key_correlations':[
            {'key_index':rows[i]['key_index'],'count':rows[i]['counts'][mask_index],'n':n,
             **correlation(rows[i]['counts'][mask_index],n)} for i in indexes]})
    return {'profile':ctx.profile,'registration_sha256':digest(recorded),'generator_binding':binding(ctx),
            'hypotheses':int(counts.size),'rows':len(rows),'plaintext_blocks':len(rows)*n,
            'familywise_holm_rejections':int(np.count_nonzero(adjusted<=.05)),
            'selected_candidates':selected,'selected_sha256':digest(selected),'selected_masks_per_key':per_key,
            'raw_file':str(_command_arg(raw)),'raw_sha256':hashlib.sha256(_relocate(raw).read_bytes()).hexdigest(),
            'correlation_bias_model':'unbiased rho^2 estimator under iid Bernoulli reference; finite-permutation p inflation applied',
            'keys_not_pooled':True,'sign_agreement_required':False,'frozen_before_validation':True}
