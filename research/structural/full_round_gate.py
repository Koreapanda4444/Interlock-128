"""Only explicitly registered, structurally grounded 8R candidates may enter28R."""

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
from research.differential.discovery import pairs, output_differences, event_values
from research.linear.discovery import agreements
from research.common.exact_statistics import pvalues, holm

LEGACY_MASK=0x001f001f<<32


def structural_basis(candidate,family,queries):
    if family!='differential' or candidate['rounds']!=8 or candidate['difference']['words']!=[1,0,0,0]:return []
    event=candidate['event'];mask=int(event.get('mask_hex') or '0',16)
    if event['kind'] not in ('bit_one','masked_zero') or mask==0 or mask&~LEGACY_MASK:return []
    return [q['query']['id'] for q in queries if q['result']=='unsat' and q['query']['rounds']==8
            and q['query']['key_model']=='free_subkeys' and 'pinned_plaintext' not in q['query']
            and 'pinned_schedule' not in q['query'] and q['query']['input_difference']==[1,0,0,0]]


def qualifies(candidate,family,classification,queries):
    basis=structural_basis(candidate,family,queries)
    statistics=(candidate['rounds']==8 and classification.get('full_round_statistical_gate_met',False))
    return {'source_rounds':candidate['rounds'],'statistical_gate':bool(statistics),'structural_basis':basis,
            'eligible':bool(statistics and basis),
            'scope':'only this registered mask/relation; requires an unpinned exact free-key8R relation plus independent A/B effect'}


def observe(ctx,candidate,family,key_index,n,label,family_id):
    plain=plain_blocks(label,28,family_id,key_index,n);key=master_key(key_index)
    raw=pairs(plain,candidate['difference']) if family=='differential' else plain
    output=ctx.oracle.crypt(key,28,raw)
    if family=='differential':count=int(event_values(output_differences(output),candidate['event']).sum())
    elif family=='linear':count=int(agreements(plain,output,[candidate['mask']])[0])
    else:raise ValueError('unimplemented full-round candidate family; refuse unregistered oracle model')
    return count,raw,output


def full_round(ctx):
    registry=json.loads(_relocate(ctx.root / 'research/phase2/registration/full_round.json').read_text())
    queries=ctx.load('impossible')['queries'];qualifications=[];sources={}
    for family,stage in (('differential','differential_validation'),('linear','linear_validation')):
        validation=ctx.load(stage)
        for c,state in zip(validation['frozen_candidates'],validation['classifications']):
            if c['rounds']!=8:continue
            identity=f'{family}:{state["candidate"]}';decision=qualifies(c,family,state,queries)
            qualifications.append({'id':identity,'family':family,**decision});sources[identity]=c
    boom=ctx.load('boomerang_validation')
    qualifications.append({'id':'boomerang','source_rounds':boom.get('candidate',{}).get('rounds'),
        'statistical_gate':boom.get('full_round_statistical_gate_met',False),'eligible':False,
        'reason':'no structurally established8R quartet candidate; a2R CCA success cannot be extended by assumption'})
    definitions=registry['hypotheses']
    if not definitions:
        return {'_status':'not_run_gate_unmet','registry_sha256':digest(registry),'qualifications':qualifications,
                'reason':'전라운드 연결 후보 미확보','full_round_hypotheses_executed':0,
                'full_round_negative_result':False,'full_round_safety_proof':False}
    allowed={q['id'] for q in qualifications if q['eligible']}
    if len(definitions)>4 or len({d['id'] for d in definitions})!=len(definitions):raise ValueError('full-round registration size/uniqueness violation')
    rows=[]
    for index,definition in enumerate(definitions):
        identity=definition['source_id']
        if identity not in allowed:raise ValueError('registered full-round hypothesis lacks independently verified structural/statistical basis')
        candidate=sources[identity]
        if definition['source_sha256']!=digest(candidate):raise ValueError('full-round candidate modified after registration')
        family=definition['family'];n=32 if ctx.profile=='smoke' else registry['discovery_n']
        for key in ctx.keys:
            count,raw,output=observe(ctx,candidate,family,key,n,'discovery',6000+index)
            rows.append({'hypothesis':definition['id'],'source_id':identity,'family':family,'candidate':candidate,
                         'key_index':key,'n':n,'count':count,'p0':candidate['event']['p0'],'raw_p':float(pvalues(count,n,candidate['event']['p0'])),
                         'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(output).hexdigest()})
            ctx.accept(f'full28:{index}:{key}')
    for row,p in zip(rows,holm([r['raw_p'] for r in rows])):row['holm_p']=p
    return {'registry_sha256':digest(registry),'qualifications':qualifications,'rows':rows,
            'frozen_definitions':definitions,'frozen_sha256':digest(definitions),
            'full_round_hypotheses_executed':len(definitions),'discovery_exploratory':True,'full_round_safety_proof':False}
