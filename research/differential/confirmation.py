"""Same selected key/fresh samples and new keys/fresh samples are separate."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import hashlib
import json
import numpy as np
from research.common.exact_runtime import digest, master_key, plain_blocks
from research.common.confirmation import confirm
from research.differential.discovery import binding, event_values, output_differences, pairs
from research.differential.events import events, verify_registration
from research.structural.witness import reference


def observe(ctx,candidate,label,key_index,n):
    difference=candidate['difference'];rounds=candidate['rounds'];key=master_key(key_index)
    raw=plain_blocks(label,rounds,1000+difference['id'],key_index,n)
    joined=pairs(raw,difference)
    old_raw=plain_blocks('discovery',rounds,1000+difference['id'],candidate['discovery_key'],ctx.samples)
    old_pairs=pairs(old_raw,difference)
    if {joined[j:j+16] for j in range(0,len(joined),16)} & {old_pairs[j:j+16] for j in range(0,len(old_pairs),16)}:
        raise AssertionError('validation reuses discovery plaintext')
    output=ctx.oracle.crypt(key,rounds,joined)
    # Independent Python checks a declared sample, not every statistical pair.
    schedule=reference.round_keys(key)
    for j in range(0,min(128,len(joined)),16):
        if output[j:j+16]!=reference.encrypt_prefix(joined[j:j+16],schedule,rounds):
            raise AssertionError('validation sampled Python/C mismatch')
    delta=output_differences(output)
    return {'count':int(event_values(delta,candidate['event']).sum()),'_inputs':joined,
            'input_sha256':hashlib.sha256(joined).hexdigest(),'output_sha256':hashlib.sha256(output).hexdigest(),
            'independent_Python_checked_blocks':min(8,len(joined)//16)}


def validate(ctx):
    frozen=ctx.load('differential')
    if frozen['profile']!=ctx.profile or frozen['registration_sha256']!=verify_registration(ctx.root) or frozen['generator_binding']!=binding(ctx):
        raise AssertionError('stale profile/registration/generator/binary evidence')
    candidates=frozen['selected_candidates']
    if digest(candidates)!=frozen['selected_sha256'] or len(candidates)!=len(ctx.rounds):raise AssertionError('changed or missing frozen candidates')
    raw=__import__('pathlib').Path(frozen['raw_count_file'])
    if hashlib.sha256(_relocate(raw).read_bytes()).hexdigest()!=frozen['raw_count_sha256']:raise AssertionError('raw matrix changed')
    records=[json.loads(line) for line in _relocate(raw).read_text().splitlines()]
    ids=[(r['rounds'],r['key_index'],r['difference_id']) for r in records]
    if len(records)!=frozen['planned_rows'] or len(set(ids))!=len(ids):raise AssertionError('partial/duplicate raw discovery rows')
    for c in candidates:
        row=next(r for r in records if (r['rounds'],r['key_index'],r['difference_id'])==(c['rounds'],c['discovery_key'],c['difference']['id']))
        if row['counts'][c['event']['id']]!=c['count'] or row['input_sha256']!=c['input_sha256']:raise AssertionError('selected row not in raw matrix')
    return confirm(ctx,candidates,observe,'differential_validation')
