"""Boolean circuit shared by degree/monomial interpretations, not by the oracle."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

from research.common.structure_inputs import REF


def mobius(values):
    result=list(values);size=len(result)
    assert size and size&(size-1)==0
    for bit in range(size.bit_length()-1):
        for i in range(size):
            if i>>bit&1:result[i]^=result[i^(1<<bit)]
    return result


S_ANF=tuple(tuple(i for i,c in enumerate(mobius([(REF.SBOX[x]>>b)&1 for x in range(16)])) if c) for b in range(4))


class Circuit:
    def __init__(self,ops):self.o=ops
    def xor(self,a,b):return [self.o.xor(x,y) for x,y in zip(a,b)]
    def rol(self,a,n):return a[-(n%32):]+a[:-(n%32)] if n%32 else list(a)
    def sub(self,word):
        result=[]
        for offset in range(0,32,4):
            for terms in S_ANF:
                value=self.o.const(0)
                for mask in terms:
                    monomial=self.o.const(1)
                    for bit in range(4):
                        if mask>>bit&1:monomial=self.o.and_(monomial,word[offset+bit])
                    value=self.o.xor(value,monomial)
                result.append(value)
        return result
    def linear(self,word):return self.xor(self.xor(word,self.rol(word,3)),self.rol(word,17))
    def add(self,u,v):
        carry=self.o.const(0);result=[]
        for a,b in zip(u,v):
            result.append(self.o.xor(self.o.xor(a,b),carry))
            carry=self.o.xor(self.o.xor(self.o.and_(a,b),self.o.and_(a,carry)),self.o.and_(b,carry))
        return result
    def fs(self,x,key):return self.linear(self.sub(self.xor(x,key)))
    def fm(self,x,key):
        y=self.sub(self.xor(x,key));u=self.add(y,self.rol(key,9));v=self.rol(self.xor(y,key),7)
        w=self.xor(self.rol(self.add(u,v),11),self.rol([self.o.and_(a,b) for a,b in zip(y,self.rol(key,3))],19))
        return self.linear(self.sub(self.xor(w,self.rol(key,13))))
    def forward(self,state,key):
        a,b,c,d=state
        a=self.xor(a,self.fs(b,key[0]));c=self.xor(c,self.fm(d,key[1]))
        b=self.xor(b,self.fm(c,key[2]));d=self.xor(d,self.fs(a,key[3]))
        return self.rol(c,5),self.rol(a,13),self.rol(d,21),self.rol(b,27)
    def reverse(self,state,key):
        c=self.rol(state[0],-5);a=self.rol(state[1],-13)
        d=self.rol(state[2],-21);b=self.rol(state[3],-27)
        d=self.xor(d,self.fs(a,key[3]));b=self.xor(b,self.fm(c,key[2]))
        c=self.xor(c,self.fm(d,key[1]));a=self.xor(a,self.fs(b,key[0]))
        return a,b,c,d


class Bits:
    def const(self,c):return c
    def xor(self,a,b):return a^b
    def and_(self,a,b):return a&b


def bits(word):return [(word>>i)&1 for i in range(32)]
def integer(word):return sum(x<<i for i,x in enumerate(word))
