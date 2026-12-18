"""Exhaust registered cubes; exact packed128-bit ANF, degrees and witnesses."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import base64
import collections
import hashlib
import json
import struct
import zlib
import numpy as np
from research.common.structure_inputs import REF, master, stream
from research.algebraic.boolean_circuit import mobius


def transform(values):
    result=values.copy()
    for bit in range(len(result).bit_length()-1):
        stride=1<<bit
        view=result.reshape(-1,2,stride,2)
        view[:,1,:,:]^=view[:,0,:,:]
    return result


def cube(structure,structure_index,key,base,label='base'):
    variables=structure['variables'];d=len(variables);indices=np.arange(1<<d,dtype=np.uint32)
    fixed=int.from_bytes(stream(label,300+structure_index,0,key,base,16),'little')
    fixed&=~sum(1<<b for b in variables)
    words=np.empty((1<<d,2),dtype='<u8');words[:,0]=fixed&((1<<64)-1);words[:,1]=fixed>>64
    for i,variable in enumerate(variables):
        words[:,variable//64]|=((indices>>i)&1).astype(np.uint64)<<np.uint64(variable%64)
    return words.tobytes()


def degrees(coeff,truth,order):
    raw=[int(row[0])|(int(row[1])<<64) for row in coeff]
    variation=np.bitwise_or.reduce(truth^truth[0],axis=0)
    pending=int(variation[0])|(int(variation[1])<<64)
    constant=raw[0];result=[0 if constant>>i&1 else -1 for i in range(128)];witness=[0 if constant>>i&1 else None for i in range(128)]
    for index in order:
        active=raw[index]&pending
        while active:
            bit=(active&-active).bit_length()-1
            result[bit]=index.bit_count();witness[bit]=index
            active&=active-1;pending&=~(1<<bit)
        if not pending:break
    assert not pending
    return result,witness


def independent_checks(truth,coeff,degree,witness):
    n=len(truth)
    if n<=256:
        # Direct subset parity, not the butterfly used by transform().
        packed=[int(row[0])|(int(row[1])<<64) for row in truth]
        for mask in range(n):
            value=0;sub=mask
            while True:
                value^=packed[sub]
                if sub==0:break
                sub=(sub-1)&mask
            assert value==(int(coeff[mask,0])|(int(coeff[mask,1])<<64))
    indices=np.arange(n,dtype=np.uint32)
    for bit in [i for i,d in enumerate(degree) if d>0][:2]:
        mask=witness[bit];select=(indices&np.uint32((n-1)^mask))==0
        value=np.bitwise_xor.reduce(truth[select],axis=0)
        assert (int(value[bit//64])>>(bit%64))&1
    assert np.array_equal(transform(coeff),truth)
    assert np.array_equal(coeff[-1],np.bitwise_xor.reduce(truth,axis=0))


def run(ctx):
    from research.algebraic.degree import degree_bounds
    upper={r['rounds']:r['coordinate_upper_bounds'] for r in degree_bounds()['forward']}
    registration=ctx.registration
    structures=registration['structures'];rounds=registration['exact_rounds']
    if ctx.profile=='smoke':
        structures=[s for s in structures if s['id'] in ('d4-s0','d4-s4')];rounds=[1,28]
    original_ids={s['id']:i for i,s in enumerate(registration['structures'])}
    orders={d:sorted(range(1<<d),key=lambda m:(-m.bit_count(),m)) for d in {s['dimension'] for s in structures}}
    raw_path=ctx.work/'subspace-cases.jsonl';count=blocks=python_checks=0;summary={};global_lower={}
    with _relocate(raw_path).open('w', encoding='utf-8') as handle:
        for s in structures:
            keys=s['keys'] if ctx.profile=='full' else [0];bases=s['bases'] if ctx.profile=='full' else [0]
            for key_index in keys:
                key=master(key_index);schedule=REF.round_keys(key)
                for base in bases:
                    plain=cube(s,original_ids[s['id']],key_index,base);plain_hash=hashlib.sha256(plain).hexdigest()
                    for r in rounds:
                        ctx.deadline.remaining();output=ctx.oracle.crypt(key,r,plain)
                        n=1<<s['dimension'];blocks+=n
                        assert len({output[i:i+16] for i in range(0,len(output),16)})==n
                        for index in (0,n-1):
                            assert output[16*index:16*(index+1)]==REF.encrypt_prefix(plain[16*index:16*(index+1)],schedule,r);python_checks+=1
                        truth=np.frombuffer(output,dtype='<u8').reshape(-1,2)
                        coeff=transform(truth);ds,top=degrees(coeff,truth,orders[s['dimension']])
                        independent_checks(truth,coeff,ds,top)
                        assert all(a<=b for a,b in zip(ds,upper[r]))
                        record={'structure':s['id'],'dimension':s['dimension'],'key_index':key_index,'base_index':base,
                            'rounds':r,'blocks':n,'plaintext_sha256':plain_hash,'truth_sha256':hashlib.sha256(output).hexdigest(),
                            'ANF_sha256':hashlib.sha256(coeff.tobytes()).hexdigest(),'coordinate_degrees':ds,
                            'highest_monomials':top,'full_cube_coefficient_hex':coeff[-1].tobytes().hex(),
                            'XOR_sum_hex':np.bitwise_xor.reduce(truth,axis=0).tobytes().hex()}
                        handle.write(json.dumps(record,separators=(',',':'))+'\n')
                        group=f'd{s["dimension"]}/r{r}'
                        value=summary.setdefault(group,{'cases':0,'minimum':128,'maximum':-1,'full_cube_one_coordinates':0})
                        value['cases']+=1;value['minimum']=min(value['minimum'],min(ds));value['maximum']=max(value['maximum'],max(ds))
                        value['full_cube_one_coordinates']+=sum(int(x).bit_count() for x in coeff[-1])
                        identity=f'r{r}/key{key_index}';old=global_lower.get(identity,[-1]*128)
                        global_lower[identity]=[max(a,b) for a,b in zip(old,ds)]
                        count+=1;ctx.accept(f'ANF:{s["id"]}:{key_index}:{base}:{r}')
                    handle.flush();ctx.flush()
    if ctx.profile=='full':assert count==registration['exact_case_count'] and blocks==registration['exact_block_count']
    raw=_relocate(raw_path).read_bytes();compressed=zlib.compress(raw,9)
    return {'evidence':'exact_math for registered restricted truth tables; not all keys/basepoints',
        'cases':count,'encrypted_blocks':blocks,'independent_Python_checked_blocks':python_checks,
        'inverse_Mobius_every_case':True,'direct_subset_parity_for_d4_d8':True,
        'highest_coefficients_independently_checked_per_case':2,'all128_full_cube_coefficients_checked':True,
        'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_bytes':len(raw),'raw_file':raw_path.name,
        'cases_jsonl_zlib_base64':base64.b64encode(compressed).decode(),'group_summary':summary,
        'global_coordinate_degree_lower_bounds_for_tested_keys':global_lower,
        'truth_tables_or_full128_variable_ANF_stored':False,
        'scope':'each2^d truth table exhausted; full-cube coefficient equals XOR; restriction degrees lower-bound the same-key full function, not its exact degree',
        'regenerate':'run.py --profile full --stages subspaces --work <fresh-build-dir> --driver <research_oracle>'}
