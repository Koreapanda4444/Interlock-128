"""Signed parity counts versus scalar bit extraction; rho and rho^2 controls."""
import hashlib
import json
from linear import agreements,masks
from stats_tools import correlation


def check():
    plain=hashlib.shake_256(b'linear independent scalar control').digest(64*16)
    cipher=hashlib.shake_256(b'linear independent output control').digest(64*16)
    definitions=masks();actual=agreements(plain,cipher,definitions)
    assert len({(d['input_bit'],d['output_bit']) for d in definitions})==384
    for d,value in zip(definitions,actual):
        expected=0
        for offset in range(0,len(plain),16):
            a=(plain[offset+d['input_bit']//8]>>(d['input_bit']%8))&1
            b=(cipher[offset+d['output_bit']//8]>>(d['output_bit']%8))&1
            expected+=a==b
        assert int(value)==expected
    unit=[{'input_bit':0,'output_bit':0}]
    assert correlation(int(agreements(plain,plain,unit)[0]),64)['signed']==1
    opposite=bytearray(plain)
    for i in range(0,len(opposite),16):opposite[i]^=1
    assert correlation(int(agreements(plain,opposite,unit)[0]),64)['signed']==-1
    assert correlation(32,64)['squared_unbiased']<0
    return {'status':'passed','scalar_mask_comparisons':384,'signs_verified':True,'finite_sample_square_bias_control':True}

if __name__=='__main__':print(json.dumps(check()))
