"""Load frozen oracles by absolute path, without changing their module sources."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
BASE = '4c91a20b08b91ed2c21720be68926469f0435db6'


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REF = load('p3_independent_reference', 'tests/reference.py')
ORACLE = load('p3_frozen_batch', 'research/phase2/oracle.py')


def stream(label, experiment, rounds, key, sample, size):
    if label not in ('key','discovery','same-key','new-key','replication','control','base'):
        raise ValueError('unregistered sample label')
    return hashlib.shake_256(b'Interlock-128/phase3/v1.0\0' + label.encode() + b'\0' +
        struct.pack('<5I', 20261204, experiment, rounds, key, sample)).digest(size)


def master(index):
    return stream('key', 0, 0, index, 0, 32)


def frozen(root=ROOT):
    root = Path(root)
    definition = json.loads((root / 'research/phase3/baseline_manifest.json').read_text())
    for name, expected in definition['sha256'].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise AssertionError('frozen baseline changed: ' + name)
    return {'status': 'passed', 'base': BASE, 'protected_files': len(definition['sha256'])}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
