# Interlock-128

[한국어](README.ko.md)

## Overview

Interlock-128 is a 128-bit block cipher with a 256-bit key and 28 rounds. This repository contains its normative definition, implementation, independent verification, analysis tools and preserved experimental evidence. It is a research project; full-round security and suitability for commercial use have not been established.

## Implementation

C11 and OpenSSL 3 implement the fixed public cipher, immutable key contexts and checked block encryption/decryption. Exact in-place operation is supported; errors preserve output. The public header is `include/interlock.h`.

The library uses C11, CMake 3.20+ and OpenSSL 3. Python 3.11+ supports tests and research; the recorded research environment uses Python 3.12. A library-only build does not need Python or solvers. Research interfaces and comparison candidates are excluded from the installed public library.

## Research results

- Reduced-round external transcripts recover expanded subkey words at one and two rounds. The two-round 32-bit recovery succeeded on 32 actual schedules with 512 chosen-plaintext queries per key; this is not master-key recovery.
- Differential and linear support relaxations give 28-round costs of 40 and 14 active FS units respectively. The linear result bounds one specified Walsh expansion term, not the full hull or security bits.
- Exact ANFs cover 2,000 registered subspaces (8,038,400 blocks). The observed 28-round degrees on 16-variable spaces are 15–16.
- Registered higher-round candidates were not confirmed; 20 structural solver questions remain unresolved. The full-round attack gate was not met.

The [integrated analysis](docs/cryptanalysis_ko.md) connects claims to assumptions, proofs, raw counts and unresolved outcomes. Detailed research documents are in Korean.

## Build and usage

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build --config Release --parallel 2
ctest --test-dir build -C Release --output-on-failure
```

Use `-DBUILD_TESTING=OFF` for a library-only build. `cmake --install build --config Release --prefix /your/prefix` installs the public library and CMake package. Consumers use `find_package(Interlock128 CONFIG REQUIRED)` and link `Interlock128::interlock`. See the [API](docs/api_ko.md) for ownership, buffers, errors and examples.

## Verification and reproducibility

```sh
python -m pip install -r research/requirements.txt
cmake -S . -B build-research -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_BUILD_BENCHMARKS=ON -DCRYPTO_BUILD_EXACT_RESEARCH=ON -DCRYPTO_BUILD_STRUCTURAL_RESEARCH=ON
cmake --build build-research --config Release --parallel 2
ctest --test-dir build-research -C Release --output-on-failure
python -m research list
python -m research verify
```

Research options default to OFF. `python -m research run EXPERIMENT --help` selects an existing runner without changing its registered inputs or budgets. Smoke checks and archived evidence replay do not repeat full research campaigns.

Tools and results are organized by subject under `research/`; shared execution and provenance code lives in `research/common`. The [evidence catalog](research/evidence/catalog.json) records original paths, sizes, SHA-256 and Git blobs alongside current locations. Immutable results, registrations and historical identifiers retain their original bytes. The source archive preserves hash-bound original source and methodology; it is distinct from the refactored active tools. Existing checkpoints may only resume with matching identities.

## Documentation

- [Normative specification](docs/spec_ko.md) · [API](docs/api_ko.md) · [Implementation](docs/implementation_ko.md)
- [Cryptanalysis](docs/cryptanalysis_ko.md) · [Security assessment](docs/security_ko.md)
- [Methodology](docs/research-methodology_ko.md) · [Build and verification](docs/validation_ko.md) · [Performance](docs/performance_ko.md)
