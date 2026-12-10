"""Exercise the installed console script against the checked-in examples."""
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
executable = shutil.which("reconcileops")
if executable is None:
    raise SystemExit("Install the wheel into the active environment before running this check.")


def call(*args, expected=0, parse=True):
    values = [str(root / x) if x.startswith("examples/") else x for x in args]
    output = subprocess.run([executable, *values], cwd=work, capture_output=True, text=True)
    if output.returncode != expected:
        raise RuntimeError(f"exit {output.returncode}, expected {expected}: {output.stdout} {output.stderr}")
    return json.loads(output.stdout) if parse else output.stdout


with TemporaryDirectory(prefix="reconcileops" + "-smoke-") as tmp:
    work = Path(tmp)
    call("examples/ledger.csv", "examples/bank.csv", "--out", str(work), parse=False)
    out = json.loads((work / "report.json").read_text(encoding="utf-8"))
    assert out["summary"]["matched"] == 2 and out["summary"]["exceptions"] == 7
    assert (work / "index.html").is_file()
print("reconcileops: installed CLI smoke test passed")
