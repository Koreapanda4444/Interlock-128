"""Sound downward-closed monomial antichains; cancellation can add false paths."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import base64
import json
import zlib
from research.common.structure_inputs import ROOT
from research.algebraic.boolean_circuit import Circuit, S_ANF, mobius


def covers(maxima,mask):return any(mask&~m==0 for m in maxima)


class Monomials:
    def __init__(self):self.fallbacks=0
    def const(self,value):return frozenset() if value==0 else frozenset((0,))
    def normalize(self,values):
        values=set(values)
        if len(values)>32:
            total=0
            for m in values:total|=m
            self.fallbacks+=1;return frozenset((total,))
        maxima=[]
        for m in sorted(values,key=lambda m:(-m.bit_count(),m)):
            if not covers(maxima,m):maxima.append(m)
        return frozenset(maxima)
    def xor(self,a,b):return self.normalize(a|b)
    def and_(self,a,b):return self.normalize(x|y for x in a for y in b)


def product_supports():
    def multiply(a,b):
        result=set()
        for x in a:
            for y in b:
                m=x|y
                if m in result:result.remove(m)
                else:result.add(m)
        return result
    rows=[]
    from research.common.structure_inputs import REF
    for outputs in range(16):
        polynomial={0}
        for b in range(4):
            if outputs>>b&1:polynomial=multiply(polynomial,set(S_ANF[b]))
        truth=[int((REF.SBOX[x]&outputs)==outputs) for x in range(16)]
        assert polynomial=={m for m,c in enumerate(mobius(truth)) if c}
        rows.append(sorted(polynomial))
    return rows


def local_checks():
    op=Monomials();c=Circuit(op)
    u=[frozenset((1<<i,)) for i in range(4)];v=[frozenset((1<<(i+4),)) for i in range(4)]
    outputs=c.add(u,v)
    for bit,bound in enumerate(outputs):
        exact=mobius([(((x&15)+(x>>4))>>bit)&1 for x in range(256)])
        assert all(not coefficient or covers(bound,mask) for mask,coefficient in enumerate(exact))
    assert covers(op.and_(u[0],u[0]),1)
    assert covers(op.xor(u[0],v[0]),1) and covers(op.xor(u[0],v[0]),16)
    # Unsound XOR-intersection and ordinary-monomial-exponent mutants omit true terms.
    assert not covers(u[0]&v[0],1)
    assert not covers(frozenset((2,)),1)
    word=[op.const(0) for _ in range(32)];word[0]=u[0]
    assert covers(c.rol(word,5)[5],1) and not covers(c.rol(word,5)[27],1)
    # A variable-aware exclusion that a degree2 upper bound alone cannot infer.
    example=op.xor(op.and_(u[0],u[1]),op.and_(u[2],u[3]))
    assert not covers(example,0b0101)
    return {'Sbox_output_product_exact_supports':product_supports(),
        'Boolean_carry_8variable_truth_space_checked':True,'copy_and_idempotence_checked':True,
        'wrong_XOR_and_nonBoolean_product_mutants_detected':True,'rotation_direction_checked':True,
        'stronger_than_degree_example':{'polynomial':'x0*x1 XOR x2*x3','target_monomial':'x0*x2','degree_bound':2,'target_degree':2,'excluded_by_variable_aware_model':True},
        'proof':'each signal covers all actual monomials by downward closure; XOR union includes cancellation; AND union of variable masks implements Boolean idempotence; maximalization preserves closure; cap replacement only enlarges it',
        'random_checks_are_soundness_proof':False}


def run(ctx):
    controls=local_checks();selected=ctx.registration['monomial_structures']
    rounds=ctx.registration['monomial_rounds']
    if ctx.profile=='smoke':selected=selected[:1];rounds=[4]
    definitions={s['id']:s for s in ctx.registration['structures']};queries=[]
    for name in selected:
        s=definitions[name];d=s['dimension'];op=Monomials();c=Circuit(op)
        variables={b:i for i,b in enumerate(s['variables'])}
        state=tuple([frozenset((1<<variables[32*w+i],)) if 32*w+i in variables else op.const(None) for i in range(32)] for w in range(4))
        key=tuple([op.const(None)]*32 for _ in range(4))
        for r in range(1,max(rounds)+1):
            state=c.forward(state,key)
            if r not in rounds:continue
            mask=(1<<d)-1;maxima=state[0][0];excluded=not covers(maxima,mask)
            queries.append({'structure':name,'rounds':r,'dimension':d,'output_bit':0,
                'maximal_masks':sorted(maxima),'full_cube_mask':mask,'excluded':excluded,
                'result':'absent_in_sound_overapproximation' if excluded else 'possible_in_overapproximation',
                'actual_coefficient_inferred_one':False,'degree_only_test':False,
                'fallback_count':op.fallbacks,'key_model':'all fixed schedules and basepoints',
                'evidence':'exact_math (inductive support inclusion); no solver UNSAT claim'})
            ctx.accept(f'monomial:{name}:{r}:bit0')
    source=ctx.report['stages'].get('subspaces')
    if source is None:
        p=ROOT/'research/phase3/results/subspaces.json'
        source=json.loads(_relocate(p).read_text()) if _relocate(p).exists() else None
    comparisons=0
    if source:
        data=source['data'];raw=zlib.decompress(base64.b64decode(data['cases_jsonl_zlib_base64']))
        by_query={(q['structure'],q['rounds']):q for q in queries}
        for line in raw.decode().splitlines():
            case=json.loads(line);q=by_query.get((case['structure'],case['rounds']))
            if q is None:continue
            bit=bytes.fromhex(case['full_cube_coefficient_hex'])[0]&1
            if q['excluded']:assert not bit,'sound monomial exclusion contradicted by exact cube'
            highest=case['highest_monomials'][0]
            if highest is not None:assert covers(q['maximal_masks'],highest)
            comparisons+=1
    return {'evidence':'exact_math, explicit sound monomial support abstraction',
        'controls':controls,'queries':queries,'exact_restricted_cases_compared':comparisons,
        'certified_integral_candidates':[q for q in queries if q['excluded']],
        'scope':'a coarser downward-closure abstraction, not complete bit-based division-property optimization; possible monomial is not coefficient1',
        'all128_output_coordinates_queried':False,'queried_output_bits':[0]}
