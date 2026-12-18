"""Binary private C adapter. Exactly one schedule expansion per request."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import command_arg as _command_arg
from pathlib import Path
import subprocess
import time


class BatchOracle:
    def __init__(self, driver, deadline=None):
        self.driver = Path(driver).resolve()
        self.deadline = deadline
        self.metrics = {"requests":0,"blocks":0,"master_key_expansions":0,"wall_seconds":0.0}

    def crypt(self, material, rounds, blocks, decrypt=False, free=False):
        if len(material) != (448 if free else 32) or not 0 <= rounds <= 28 or len(blocks)%16:
            raise ValueError("invalid schedule, prefix or batch length")
        if len(blocks) > 64*1024*1024:
            raise ValueError("batch exceeds registered adapter memory limit")
        if self.metrics["blocks"]+len(blocks)//16 > 2**28:
            raise ValueError("registered block-query ceiling exceeded")
        timeout = min(120,self.deadline.remaining()) if self.deadline else 120
        start = time.monotonic()
        result = subprocess.run([str(_command_arg(self.driver)),"free" if free else "master",
            "dec" if decrypt else "enc",str(_command_arg(rounds))],input=material+blocks,capture_output=True,timeout=timeout)
        self.metrics["wall_seconds"] += time.monotonic()-start
        self.metrics["requests"] += 1
        self.metrics["blocks"] += len(blocks)//16
        self.metrics["master_key_expansions"] += int(not free)
        if result.returncode or len(result.stdout) != len(blocks):
            raise RuntimeError("batch oracle failed: "+result.stderr.decode(errors="replace"))
        if self.deadline: self.deadline.remaining()
        return result.stdout
