
# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, command_arg as _command_arg
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from research.common.baseline_inputs import BudgetExceeded, Deadline, Driver, ResearchFailure, research_key, stream


def main(driver):
    direct = b"Interlock-128/research\0discovery\0" + struct.pack("<IIII",20261109,4,31,0)
    import hashlib
    assert stream("discovery",4,31,0,64) == hashlib.shake_256(direct).digest(64)
    assert research_key(0) == stream("key",0,0,0,32)
    try:
        Deadline(0).check()
    except BudgetExceeded:
        pass
    else:
        raise AssertionError("zero budget did not expire")
    try:
        Driver(driver,Deadline(10)).raw("invalid\n")
    except ResearchFailure:
        pass
    else:
        raise AssertionError("driver failure was accepted")
    try:
        Driver([sys.executable,"-c","import time; time.sleep(1)"],Deadline(0.02)).raw("")
    except BudgetExceeded:
        pass
    else:
        raise AssertionError("driver timeout was not classified")
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder)/"incomplete.json"
        result = subprocess.run([sys.executable, str(_command_arg(_REPO_ROOT / 'research/experiments/statistical_suite.py')), '--driver', str(_command_arg(driver)), '--output', str(_command_arg(output)), '--budget-seconds', '0'], capture_output=True, text=True, timeout=10, check=False)
        report = json.loads(_relocate(output).read_text())
        assert result.returncode == 2 and report["status"] == "incomplete"
        assert "error" not in report and report["provenance"]["driver_sha256"]
        result = subprocess.run([sys.executable, str(_command_arg(_REPO_ROOT / 'research/experiments/statistical_suite.py')), '--driver', str(_command_arg(Path(folder) / 'missing-driver')), '--output', str(_command_arg(output))], capture_output=True, text=True, timeout=10, check=False)
        report = json.loads(_relocate(output).read_text())
        assert result.returncode == 1 and report["status"] == "failed" and report["phase"] == "initialization"
    print("research framing, reproducibility, failure, timeout and incomplete checkpoint passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--driver",type=Path,required=True)
    main(parser.parse_args().driver)
