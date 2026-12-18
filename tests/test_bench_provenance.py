"""A source archive can be benchmarked without inventing a Git source identity."""
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.run import git_head

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    assert git_head(root) is None
    with patch('bench.run.subprocess.check_output', side_effect=FileNotFoundError):
        assert git_head(root) is None
    with patch('bench.run.subprocess.check_output', return_value=str(root.parent) + '\n' + 'a' * 40 + '\n'):
        assert git_head(root) is None  # An enclosing repository is not this source.
print('Source archives and missing Git preserve hashes without a false commit identity')
