"""Distinct multibit inputs and exact predicate serialization, no cipher assumptions."""
import json
from pathlib import Path
import struct
from families import differences,events,verify_registration


def check():
    diffs=differences();predicates=events()
    assert len(diffs)==len({d['hex'] for d in diffs})==134
    assert all(sum(x.bit_count() for x in d['words'])>1 for d in diffs[128:])
    for d in diffs:assert struct.pack('<4I',*d['words']).hex()==d['hex']
    assert len(predicates)==166 and len({p['name'] for p in predicates})==166
    assert predicates[164]['mask_hex']=='0000000000000000001f001f00000000'
    assert predicates[165]['values']==[0x04004801,0x6c001800,0x94006801,0xfc003800]
    verify_registration(Path(__file__).resolve().parents[2])
    return {'status':'passed','unique_differences':134,'structured_multibit':6,'registered_events':166}

if __name__=='__main__':print(json.dumps(check()))
