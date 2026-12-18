"""Canonical differences and output predicates, fixed before discovery."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import json
from pathlib import Path
import struct
from research.common.exact_runtime import digest

M=2**128
TWO=(0x04004801,0x6c001800,0x94006801,0xfc003800)


def differences():
    result=[]
    for bit in range(128):
        value=1<<bit;words=[(value>>(32*j))&0xffffffff for j in range(4)]
        result.append({'id':len(result),'name':f'bit-{bit:03d}','words':words,'hex':struct.pack('<4I',*words).hex()})
    structured=((3,0,0,0),(0x00010001,0,0,0),(0xffffffff,0,0,0),(1,1,0,0),(1,0,1,0),(1,0,0,1))
    for words in structured:result.append({'id':len(result),'name':f'structured-{len(result)-128}','words':list(words),'hex':struct.pack('<4I',*words).hex()})
    if len(result)!=134 or len({x['hex'] for x in result})!=134:raise AssertionError('registered134 differences not unique')
    return result


def events():
    result=[]
    def add(name,kind,mask=None,values=None):
        if kind=='bit_one':numerator=2**127
        elif kind=='masked_zero':numerator=2**(128-mask.bit_count())-1
        else:numerator=len(values)*2**96
        result.append({'id':len(result),'name':name,'kind':kind,'mask_hex':f'{mask:032x}' if mask is not None else None,
                       'values':list(values) if values is not None else None,'null_numerator':str(_command_arg(numerator)),'null_denominator':str(_command_arg(M-1)),
                       'p0':numerator/(M-1)})
    for bit in range(128):add(f'output-bit-{bit:03d}-one','bit_one',1<<bit)
    for n in range(32):add(f'nibble-{n:02d}-zero','masked_zero',15<<(4*n))
    for w in range(4):add(f'word-{w}-zero','masked_zero',0xffffffff<<(32*w))
    add('legacy-word1-10bits-zero','masked_zero',0x001f001f<<32)
    add('legacy-word0-four-values','word0_set',values=TWO)
    if len(result)!=166:raise AssertionError('event family count changed')
    return result


def registration():
    return {'id':'P2-DIFF-v1','revision':1,'rounds':[4,5,6,8],'keys':list(range(8)),'pairs_per_key':1024,
            'differences':differences(),'events':events(),'hypotheses':4*8*134*166,'sample_family_ids':'1000+difference_id',
            'selection':'one minimum raw two-sided p per round; ties key,difference_id,event_id; retain even if Holm not significant',
            'A_pairs':16384,'B_keys':list(range(8,24)),'B_pairs_per_key':16384,'minimum_effect':0.02,'power_target':0.8,
            'A_family':4,'B_family':64,'replication_family':32,'alpha':0.05}


def verify_registration(root):
    path=Path(root)/'research/phase2/registration/differential.json'
    registered=json.loads(_relocate(path).read_text())
    if registered!=registration():raise AssertionError('canonical differential registration changed after freezing')
    return digest(registered)


if __name__=='__main__':print(json.dumps(registration(),sort_keys=True,indent=2))
