# Analysis tools and evidence

Research areas describe technical responsibility. Historical experiment IDs remain inside immutable registrations and data because they define input streams and evidence provenance.

| Area | Responsibility |
| --- | --- |
| [`algebraic/`](algebraic) | Components, carry, degree, ANF and cubes |
| [`differential/`](differential) | Input differences, screening, independent confirmation and probability relations |
| [`key_schedule/`](key_schedule) | Expanded-subkey recovery and schedule assumptions |
| [`linear/`](linear) | Mask propagation, Walsh relations and scoped hull analysis |
| [`structural/`](structural) | Exact models, support propagation, witnesses and bounds |

`common/` supplies shared deterministic inputs, execution accounting, checkpoint/provenance contracts and the relocation reader. `experiments/` selects registered suites; `results/` contains preserved observations by subject; `evidence/` verifies their original bytes and historical sources. `tests/research/` contains regression controls, separately from experiment runners.

```sh
python -m research list
python -m research verify
python -m research run EXPERIMENT --help
python -m research locate ORIGINAL_REPOSITORY_PATH
```

See [integrated findings](../docs/cryptanalysis_ko.md), [methodology](../docs/research-methodology_ko.md) and [build/replay instructions](../docs/validation_ko.md). Existing full profiles retain their registered budgets; they are not part of routine verification. Refactored tools produce current identities and do not resume a historical checkpoint with different source fingerprints.
