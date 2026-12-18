"""Reject changed live evidence/core without rewriting any repository file."""
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research.common import layout

layout.verify()
raw_read = Path.read_bytes
rows = layout.catalog()['records']
for row in [next(r for r in rows if not r['source_archived']), next(r for r in rows if r['path'].startswith('src/')), {'destination': 'research/evidence/' + layout.catalog()['source_archive']}]:
    target = layout.ROOT / row['destination']
    def corrupted(path):
        raw = raw_read(path)
        return raw + b'changed' if path == target else raw
    with patch.object(Path, 'read_bytes', corrupted):
        try:
            layout.verify()
        except AssertionError:
            pass
        else:
            raise AssertionError('changed bytes accepted: ' + row['destination'])
for invalid in ('../outside', '/absolute'):
    try:
        layout.original_bytes(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid original path accepted')
print('Original blobs, current evidence/core, normative sections and tamper rejection passed')
