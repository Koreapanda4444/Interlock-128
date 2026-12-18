"""Fresh observations retain each key's correlation sign and squared-bias control."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import hashlib
import json
from pathlib import Path
from research.common.exact_runtime import digest, master_key, plain_blocks
from research.common.confirmation import confirm
from research.linear.discovery import agreements, binding, registration
from research.structural.witness import reference


def observe(ctx,candidate,label,key_index,n):
    rounds=candidate['rounds'];key=master_key(key_index)
    plain=plain_blocks(label,rounds,2000,key_index,n)
    old=plain_blocks('discovery',rounds,2000,candidate['discovery_key'],ctx.samples)
    if {plain[i:i+16] for i in range(0,len(plain),16)}&{old[i:i+16] for i in range(0,len(old),16)}:
        raise AssertionError('linear validation reuses discovery data')
    cipher=ctx.oracle.crypt(key,rounds,plain)
    schedule=reference.round_keys(key)
    for offset in range(0,min(128,len(plain)),16):
        if reference.encrypt_prefix(plain[offset:offset+16],schedule,rounds)!=cipher[offset:offset+16]:
            raise AssertionError('linear sampled independent Python mismatch')
    return {'count':int(agreements(plain,cipher,[candidate['mask']])[0]),'_inputs':plain,
            'input_sha256':hashlib.sha256(plain).hexdigest(),'output_sha256':hashlib.sha256(cipher).hexdigest(),
            'independent_Python_checked_blocks':min(8,n)}


def validate(ctx):
    frozen=ctx.load('linear')
    if frozen['profile']!=ctx.profile or frozen['registration_sha256']!=digest(registration()) or frozen['generator_binding']!=binding(ctx):
        raise AssertionError('stale linear generator/registration/profile/binary')
    if digest(frozen['selected_candidates'])!=frozen['selected_sha256']:raise AssertionError('linear candidates changed')
    raw=Path(frozen['raw_file'])
    if hashlib.sha256(_relocate(raw).read_bytes()).hexdigest()!=frozen['raw_sha256']:raise AssertionError('linear raw evidence changed')
    rows=[json.loads(line) for line in _relocate(raw).read_text().splitlines()]
    if len(rows)!=frozen['rows'] or len({(r['rounds'],r['key_index']) for r in rows})!=len(rows):
        raise AssertionError('missing/duplicate raw linear rows')
    return confirm(ctx,frozen['selected_candidates'],observe,'linear_validation',linear=True)
