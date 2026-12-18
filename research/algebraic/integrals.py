"""Exhaust specified 16/256-input structures; never quantify all basepoints/keys."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import hashlib
import json
import struct
import numpy as np
from research.common.exact_runtime import master_key, plain_blocks, digest

MASK=(1<<128)-1
STRUCTURES=[{'id':2*w+j,'word':w,'bits':bits} for w in range(4) for j,bits in enumerate((4,8))]


def structure(base,definition):
    values=list(struct.unpack('<4I',base));w=definition['word'];bits=definition['bits'];values[w]&=~((1<<bits)-1)
    blocks=[]
    for x in range(1<<bits):
        row=values.copy();row[w]|=x;blocks.append(struct.pack('<4I',*row))
    if len(set(blocks))!=1<<bits:raise AssertionError('integral structure not exhaustive/distinct')
    return b''.join(blocks),values


def inspect(ctx,rounds,key_index,definition,base_index):
    base=plain_blocks('integral',rounds,3000+definition['id'],key_index,1,replicate=base_index)
    inputs,words=structure(base,definition);n=1<<definition['bits']
    output=ctx.oracle.crypt(master_key(key_index),rounds,inputs)
    array=np.frombuffer(output,dtype='<u4').reshape(n,4)
    xor_words=np.bitwise_xor.reduce(array,axis=0).tolist()
    sums=[int(v)&0xffffffff for v in array.sum(axis=0,dtype=np.uint64)]
    if rounds==0:
        expected=[(n*v+(n*(n-1)//2 if j==definition['word'] else 0))&0xffffffff for j,v in enumerate(words)]
        if xor_words!=[0,0,0,0] or sums!=expected:raise AssertionError('identity integral control failed')
    ctx.accept(f'integral:{rounds}:{key_index}:{definition["id"]}:{base_index}')
    return {'rounds':rounds,'key_index':key_index,'structure':definition,'base_index':base_index,'n':n,
            'xor_words':xor_words,'sum_words_mod2_32':sums,'input_sha256':hashlib.sha256(inputs).hexdigest(),
            'output_sha256':hashlib.sha256(output).hexdigest()}


def integral(ctx):
    registration=json.loads(_relocate(ctx.root / 'research/phase2/registration/integral.json').read_text())
    definitions=STRUCTURES if ctx.profile=='full' else STRUCTURES[:2]
    bases=range(4) if ctx.profile=='full' else range(1)
    controls=[inspect(ctx,0,0,s,0) for s in definitions]
    rows=[];groups=[];raw=ctx.work/'integral-structures.jsonl'
    with _relocate(raw).open('w') as handle:
        for rounds in ctx.rounds:
            for definition in definitions:
                zero_mask=MASK
                for key in ctx.keys:
                    for base in bases:
                        row=inspect(ctx,rounds,key,definition,base);rows.append(row)
                        value=sum(word<<(32*j) for j,word in enumerate(row['xor_words']))
                        zero_mask&=~value&MASK
                        handle.write(json.dumps(row,separators=(',',':'))+'\n')
                groups.append({'rounds':rounds,'structure':definition,'discovery_cohorts':len(ctx.keys)*len(bases),
                               'bits_zero_in_every_sampled_xor':f'{zero_mask:032x}'})
                print(f'integral {rounds}R structure{definition["id"]}: sampled-balanced bits {zero_mask.bit_count()}',flush=True)
    # New-base A and new-key/new-base B are conditional exploratory replication,
    # not an all-keys theorem or a hidden confirmatory multiple-test claim.
    validation=[]
    for group in groups:
        mask=int(group['bits_zero_in_every_sampled_xor'],16)
        if not mask:continue
        for label,keys in (('same-key-new-bases',ctx.keys),('new-key-new-bases',ctx.new_keys)):
            tested=surviving=0
            for key in keys:
                for base in range(4,8):
                    row=inspect(ctx,group['rounds'],key,group['structure'],base);tested+=1
                    value=sum(word<<(32*j) for j,word in enumerate(row['xor_words']))
                    surviving+=int(value&mask==0)
            validation.append({'rounds':group['rounds'],'structure':group['structure'],'mask':f'{mask:032x}',
                               'branch':label,'cohorts':tested,'all_mask_bits_balanced_cohorts':surviving,
                               'evidence':'finite sampled-key/basepoint exploratory replication'})
    return {'registration_sha256':digest(registration),'structures_exhausted':len(rows),
            'encrypted_blocks':sum(r['n'] for r in rows),'groups':groups,'identity_controls':controls,
            'exploratory_validation':validation,'conditional_groups_entered':sum(bool(int(g['bits_zero_in_every_sampled_xor'],16)) for g in groups),
            'raw_file':str(_command_arg(raw)),'raw_sha256':hashlib.sha256(_relocate(raw).read_bytes()).hexdigest(),
            'all_keys_or_all_basepoints_proved':False,'inference':'exact exhaustions of named structures only; no simultaneous statistical claim'}
