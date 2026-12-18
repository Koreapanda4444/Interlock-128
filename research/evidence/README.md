# Evidence provenance

`catalog.json` records the original main commit and, for every original tracked file, its path, byte length, SHA-256, Git blob and current destination. Disposition distinguishes byte-preserving relocation from refactored code or consolidated documentation. Original hashes are never replaced with hashes of new content.

All original result data remains live at subject-based destinations. Registered inputs, manifests, solver/witness records and compressed files retain their bytes. `original-source.tar.gz` preserves original source, normative/preregistration documents and historical work records required to interpret existing source hashes. Its SHA-256 is pinned in the catalog. It is not the active implementation.

```sh
python -m research verify
python -m research locate ORIGINAL_REPOSITORY_PATH
```

Verification compares original archive members and relocated evidence with the original sizes, SHA-256 and Git blobs. It also compares live production sources, public headers, KAT/reference and registrations/data with the original bytes. `normative-sections.json` pins the unchanged normative definition/API/vector sections of the consolidated specification. Regression tests reject changed live evidence/core and invalid original-path identifiers.

After verification, the source archive can be unpacked into a separate empty directory for source-specific historical reproduction. It has original relative paths and no `.git` metadata. The catalog names its original Git commit. The current layout reader maps historical file references in saved records without rewriting those records; new executions bind current tools. See [verification](../../docs/validation_ko.md).
