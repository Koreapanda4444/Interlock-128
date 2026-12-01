"""Fast event counters against direct 128-bit predicates and signed-count tails."""
import hashlib
import json
import numpy as np
from differential import counts,event_values,pairs
from families import differences,events,TWO
from stats_tools import pvalues


def check():
    raw=bytes(16)+b''.join(v.to_bytes(16,'little') for v in TWO)+hashlib.shake_256(b'predicate checks').digest(32*16)
    data=np.frombuffer(raw,dtype=np.uint8).reshape(-1,16)
    fast=counts(data)
    for e,actual in zip(events(),fast):
        mask=int(e['mask_hex'],16) if e['mask_hex'] else None
        values=[int.from_bytes(row.tobytes(),'little') for row in data]
        if e['kind']=='bit_one':expected=sum(bool(v&mask) for v in values)
        elif e['kind']=='masked_zero':expected=sum(v&mask==0 for v in values)
        else:expected=sum((v&0xffffffff) in TWO for v in values)
        assert int(actual)==expected==int(event_values(data,e).sum()),e['name']
    assert float(pvalues(np.uint64(0),1024,1e-6))==1
    try:pairs(bytes(16)*2,differences()[0])
    except AssertionError:pass
    else:raise AssertionError('overlapping pairs not rejected')
    return {'status':'passed','event_predicates_compared':166,'unsigned_zero_tail_checked':True,'duplicate_pairs_rejected':True}

if __name__=='__main__':print(json.dumps(check()))
