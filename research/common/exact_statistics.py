"""Conservative discrete tails, Holm under arbitrary dependence and exact power."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from scipy.stats import binom
from statistics import NormalDist


REGISTERED_QUERY_BOUND=2**28


def permutation_tv(n):
    # Covers both the current sample and adaptive selection from all earlier
    # registered experiment queries, rather than within-cohort collisions only.
    q=max(n,REGISTERED_QUERY_BOUND)
    return 4*q*q/(2**128-2*q)


def pvalues(counts,n,p0):
    counts=np.asarray(counts,dtype=np.int64)
    if n<=0 or np.any(counts<0) or np.any(counts>n):raise ValueError("invalid binomial counts")
    return np.minimum(1.0,2*np.minimum(binom.cdf(counts,n,p0),binom.sf(counts-1,n,p0))+permutation_tv(n))


def holm(values):
    values=np.asarray(values,dtype=float)
    if values.ndim!=1 or np.any(~np.isfinite(values)) or np.any((values<0)|(values>1)):
        raise ValueError('p-values must be a finite vector in [0,1]')
    order=np.argsort(values,kind='stable');m=len(values)
    adjusted=np.minimum(1,np.maximum.accumulate((m-np.arange(m))*values[order]))
    result=np.empty(m);result[order]=adjusted
    return result.tolist()


def power(n,p0,effect,family,alpha=0.05):
    tail=max(0.0,(alpha/family-permutation_tv(n))/2)
    if tail<=0:raise ValueError("query-history null bound exceeds testing alpha")
    lower=int(binom.ppf(tail,n,p0))
    while lower>=0 and binom.cdf(lower,n,p0)>tail:lower-=1
    upper=int(binom.isf(tail,n,p0))+1
    while upper<=n and binom.sf(upper-1,n,p0)>tail:upper+=1
    alternatives=[x for x in (p0-effect,p0+effect) if 0<=x<=1]
    powers=[float(binom.cdf(lower,n,p)+binom.sf(upper-1,n,p)) for p in alternatives]
    return {'n':n,'p0':p0,'minimum_probability_shift':effect,'family':family,'alpha':alpha,
            'method':'exact binomial rejection region, Bonferroni planning for Holm',
            'rejection_counts':{'at_most':lower,'at_least':upper},'alternative_probabilities':alternatives,
            'power_by_direction':powers,'minimum_power':min(powers),'target':0.8,'adequate':min(powers)>=0.8}


def wilson(count,n):
    if n<=0 or not 0<=count<=n:raise ValueError('invalid count')
    z=NormalDist().inv_cdf(.975);p=count/n;d=1+z*z/n
    center=(p+z*z/(2*n))/d;radius=z*((p*(1-p)/n+z*z/(4*n*n))**.5)/d
    return [0.0 if count==0 else center-radius,1.0 if count==n else center+radius]


def correlation(count,n):
    signed=(2*count-n)/n
    return {'signed':signed,'squared_unbiased':(n*signed*signed-1)/(n-1),'null_expected_raw_square':1/n,
            'absolute_is_biased_no_unbiased_absolute_claim':True}
