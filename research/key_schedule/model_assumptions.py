"""Structural feasibility review, not a key-schedule security proof."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate
import hashlib
from research.common.structure_inputs import ROOT, REF, master


def run(ctx):
    # Confirm that the reviewed schedule source is still the frozen one and its
    # entire 32-byte master key is one SHAKE input, rather than disjoint key parts.
    source=_relocate(ROOT / 'src/interlock_key.c').read_text()
    assert 'parts[1].data = key' in source and 'stream[448]' in source
    schedules=[REF.round_keys(master(i)) for i in range(32)]
    assert all(len(s)==28 and all(len(k)==4 for k in s) for s in schedules)
    sizes=[{'rounds':r,'state_bits_per_execution':128*(r+1),
            'free_subkey_bits':128*r,'Sbox_components_per_execution':48*r,
            '32bit_additions_per_execution':4*r,'carry_wires_per_execution':4*31*r,
            'master_bits_with_actual_schedule':256,'SHAKE_circuit_included':False} for r in (1,2,4,8,28)]
    ctx.accept('MITM-algebraic-related-key-model-review')
    return {'evidence':'exact structural accounting; feasibility conclusions limited to this analysis',
        'schedule_source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'schedule_image_bound':'at most2^256 schedules, compared with2^3584 arbitrary expanded schedules',
        'MITM':{'independent_master_partition_established':False,'experiment_status':'not_run_gate_unmet',
            'reason':'one SHAKE input consumes the full master; slicing output roundkeys does not establish independent master-bit partitions; no separation theorem or reduced-time master recovery derived',
            'cost_without_new_structure':'two2^256 master searches or storage of all key-labelled midpoint states gives no established improvement over same-target exhaustive search'},
        'algebraic':{'system_sizes':sizes,'free_key_solutions_are_actual_master_solutions':False,
            'grounded_new_simplification':False,'experiment_status':'not_run_gate_unmet',
            'existing2R_expanded_word_recovery':'phase2 baseline only, not new phase3 master-key recovery',
            'size_is_not_an_attack_complexity_bound':True},
        'related_master_key':{'master_relation_and_nonrandom_hypothesis':None,'experiment_status':'not_run_gate_unmet',
            'reason':'no concrete master-key relation realizing useful related expanded words; arbitrary related subkeys are a different oracle model'},
        'actual_SHAKE_information_theoretic_independence_claim':False,
        'key_schedule_avalanche_rerun_as_evidence':False,'master_key_recovered':False}
