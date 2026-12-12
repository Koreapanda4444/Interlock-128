# Interlock-128

[한국어](README.ko.md)

## Overview

Interlock-128 is an experimental block cipher with 128-bit blocks, a 256-bit key and 28 rounds. This repository contains its C11 implementation, an independent Python reference, bounded cryptanalysis and reproducible measurements. The [Korean specification](docs/spec_ko.md) is normative.

The repository includes reduced-round attack experiments and structural analysis across all 28 rounds. The results and unresolved questions are scoped by their models; they do not establish full-round security or approval for protecting real secrets.

## Implementation

The public header, [`interlock.h`](include/interlock.h), provides an opaque key context and fixed 28-round encryption/decryption. Key expansion uses OpenSSL SHAKE256 with the specified domain and little-endian serialization.

The API checks lengths, output capacity and partial overlap, supports exact in-place processing, and preserves caller outputs on failure. Contexts own their expanded keys and cleanse them before release. Independent calls can share an immutable live context. The [API guide](docs/api_ko.md) defines ownership, error priority and buffer contracts.

Reduced-round and free-subkey interfaces belong to private validation/research targets and are absent from the installed library. The public API processes individual blocks; it provides no authentication or encryption mode.

## Research results

| Phase | Verified results |
| --- | --- |
| First | Component identities and inverse checks, one-round recovery of two expanded subkey words, and bounded differential, linear and structural experiments. |
| Second | Exact bit-vector checks and concrete counterexamples to extending the earlier low-round property; recovery of one 32-bit round-two expanded subkey word using 512 chosen-plaintext queries per key on 32 test keys; independent reproduction of a two-round boomerang observation under encryption/decryption oracle access. |
| Third | All-round structural lower bounds (28R: 40 differential activity units and 14 FS linear units), forward/inverse degree bounds, and 2,000 exhaustive restricted-space ANFs. Registered monomial/join analyses produced no new attack candidate; bounded solver questions remain unresolved. |

Registered differential/linear candidates at 4, 5, 6 and 8 rounds did not reproduce the specified effect on confirmation samples. No candidate met the gate for a 28-round attack experiment, so that experiment was not run. Subkey recovery is not master-key recovery.

The [third-phase report](docs/phase3/report_ko.md) explains the bound definitions, exact ANFs, unresolved queries and [evidence manifest](research/phase3/results/manifest.json). Activity counts are not full-cipher probabilities or security bits.

The [second-phase report](docs/phase2/report_ko.md) links the equations, exact query assumptions, raw counts, witnesses and resource records. The [stored summary](research/phase2/results/full-summary.json) binds stage records and observation hashes. First-phase evidence remains in [`research/results/`](research/results/). Scalar optimization measurements did not justify replacing the original core; the [benchmark report](docs/benchmark_ko.md) records the decision and comparison conditions.

## Build and usage

Requires CMake 3.20+, a C11 compiler and OpenSSL 3.x development files. Tests require Python 3.11+; the library itself does not.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build --config Release --parallel 4
ctest --test-dir build -C Release --output-on-failure
```

To install only the public library:

```sh
cmake -S . -B build-lib -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build build-lib --config Release
cmake --install build-lib --config Release --prefix /your/prefix
```

Consumers use `find_package(Interlock128 CONFIG REQUIRED)` and `Interlock128::interlock`. The [standalone consumer](tests/consumer/consumer.c) demonstrates context lifetime, encryption/decryption and a fixed known-answer check. The installed package locates OpenSSL as an external dependency.

Optional targets are enabled explicitly:

```sh
python -m pip install -r research/phase2/requirements.txt -r research/phase3/requirements.txt
cmake -S . -B build-research -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_BUILD_PHASE2=ON -DCRYPTO_BUILD_PHASE3=ON -DCRYPTO_BUILD_BENCHMARKS=ON
cmake --build build-research --config Release --parallel 4
ctest --test-dir build-research -C Release --output-on-failure
cmake --build build-research --config Release --target phase2-smoke
cmake --build build-research --config Release --target phase3-smoke
cmake --build build-research --config Release --target phase3-verify
```

Research and benchmark options default to OFF. Pinned scientific Python/Z3 packages are research dependencies only. Recorded full-run and measurement commands are in the [build guide](docs/build_ko.md) and [research report](docs/phase2/report_ko.md); outputs are written under the build directory.

## Verification

Checks cover fixed KATs, independent C/Python comparison of 1,024 cases across all 29 prefixes, key schedules, failure injection, buffer/ownership contracts, concurrency and deterministic fuzzing. Installation tests relocate the prefix and build an external consumer, including checks for private-symbol isolation. Second-phase checks verify the frozen baseline, model agreement, attack boundaries and stored evidence integrity.

For Linux GCC/Clang memory checks:

```sh
cmake -S . -B build-sanitize -DCMAKE_BUILD_TYPE=Debug -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_ENABLE_SANITIZERS=ON
cmake --build build-sanitize --parallel 4
ctest --test-dir build-sanitize --output-on-failure
```

[GitHub Actions](https://github.com/Koreapanda4444/Interlock-128/actions) runs Linux GCC/Clang, macOS and Windows checks, Linux sanitizers with leak detection, and separate pinned second-phase and third-phase regression jobs. A local environment that blocks LeakSanitizer process inspection cannot provide a leak-check result; that limitation is documented separately from ASan/UBSan results.

## Documentation

- [Specification](docs/spec_ko.md) · [API](docs/api_ko.md) · [Build and installation](docs/build_ko.md)
- [First-phase findings](docs/security_ko.md) · [Second-phase report](docs/phase2/report_ko.md) · [Research protocol](docs/phase2/protocol_ko.md)
- [Validation](docs/validation_ko.md) · [Sanitizer scope](docs/sanitizers_ko.md) · [Implementation review](docs/implementation_audit_ko.md)
- [Measurements](docs/benchmark_ko.md) · [Research handoff](docs/handoff_ko.md) · [Second-phase acceptance](docs/phase2/acceptance_ko.md)

Detailed research documents remain in Korean. The owner has not selected a distribution license. OpenSSL is an external dependency with its own license.
