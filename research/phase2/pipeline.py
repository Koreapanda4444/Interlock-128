"""Ordered implemented stages; unimplemented work is never registered as success."""
import hashlib
from common import digest,master_key,plain_blocks,stream
from stats_tools import power


def foundation(ctx):
    keys=[master_key(i) for i in range(32)]
    if len(set(keys))!=32:raise AssertionError('key stream collision')
    seed_bytes=(20261118).to_bytes(4,'little')
    expected=hashlib.shake_256(b'Interlock-128/phase2/v1.1\0model\0'+seed_bytes+bytes(16)).digest(64)
    if stream('model',0,0,0,64)!=expected:raise AssertionError('stream framing mismatch')
    samples={label:plain_blocks(label,4,0,0,32) for label in ('discovery','same-key','new-key','replication')}
    sets=[{raw[j:j+16] for j in range(0,len(raw),16)} for raw in samples.values()]
    if any(a&b for i,a in enumerate(sets) for b in sets[i+1:]):raise AssertionError('sample domain overlap')
    plans={str(m):power(16384,.5,.02,m) for m in (4,32,64)}
    if not all(p['adequate'] for p in plans.values()):raise AssertionError('registered validation power insufficient before results')
    ctx.accept('foundation')
    return {'domain_framing_verified':True,'key_partition_unique':32,'sample_domains_disjoint_in_check':True,
            'power_plans_before_confirmatory_data':plans,'stream_fingerprints':{k:hashlib.sha256(v).hexdigest() for k,v in samples.items()},
            'checkpoint_not_resume':'no resume; duplicate completed-case IDs rejected; use a fresh work directory'}


STAGES={'foundation':(foundation,True)}
from dependencies import dependencies
STAGES['dependencies']=(dependencies,True)

def model_validation(ctx):
    from test_model import check
    ctx.deadline.remaining();result=check(ctx.args.driver);ctx.deadline.remaining();ctx.accept('exact-model-values')
    return result
STAGES['model']=(model_validation,True)
from witness import cross_validate
STAGES['witnesses']=(cross_validate,True)
from impossible import impossible
STAGES['impossible']=(impossible,True)
from differential import discovery
STAGES['differential']=(discovery,True)
from validate_differential import validate as validate_differential
STAGES['differential_validation']=(validate_differential,True)
from integral import integral
STAGES['integral']=(integral,True)
from linear import linear
STAGES['linear']=(linear,True)
from validate_linear import validate as validate_linear
STAGES['linear_validation']=(validate_linear,True)
from boomerang import boomerang
STAGES['boomerang']=(boomerang,True)
from validate_boomerang import validate_boomerang
STAGES['boomerang_validation']=(validate_boomerang,False)
from subkey import subkey
STAGES['subkey']=(subkey,True)
from master_schedules import master_schedules
STAGES['master_schedules']=(master_schedules,True)
from full_round import full_round
STAGES['full_round']=(full_round,False)
from independent_full import independent_full
STAGES['independent_full_round']=(independent_full,False)
from costs import costs
STAGES['costs']=(costs,True)
from negative import negative
STAGES['negative']=(negative,True)
