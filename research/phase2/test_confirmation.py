"""Controls: retain weak-key evidence and opposite-sign correlations across keys."""
import hashlib
import json
from types import SimpleNamespace
from confirmation import confirm


def check():
    ids=set()
    def accept(case):
        if case in ids:raise AssertionError('duplicate control case')
        ids.add(case)
    ctx=SimpleNamespace(profile='full',validation_samples=16384,new_keys=tuple(range(8,24)),
                        accept=accept,save=lambda *args:None)
    candidates=[{'rounds':4,'discovery_key':0,'event':{'p0':.5}},
                {'rounds':8,'discovery_key':1,'event':{'p0':.5}}]
    def synthetic(ctx,c,label,key,n):
        # Mock data explicitly test classifier semantics; no cipher experiment.
        count=n//2
        if label=='same-key':count=n
        if c['rounds']==8 and label=='new-key' and key in (8,9):count=n if key==8 else 0
        raw=hashlib.shake_256(f"control {c['rounds']} {label} {key}".encode()).digest(16)
        return {'count':count,'_inputs':raw,'fixture':'synthetic classifier control, not evidence'}
    result=confirm(ctx,candidates,synthetic,'synthetic-control',linear=True)
    first,second=result['classifications']
    assert first['classification']=='key-specific reproduction / weak-key candidate'
    assert second['B_keys_at_interest']==[8,9]
    rho=[r['correlation']['signed'] for r in result['cohorts']['B'] if r['candidate']==1 and r['key_index'] in (8,9)]
    assert rho==[1,-1]
    assert result['registered_family_sizes']['replication']==16
    return {'status':'passed','weak_key_not_discarded':True,'opposite_signs_not_averaged_away':True,'no_reselection':True}

if __name__=='__main__':print(json.dumps(check()))
