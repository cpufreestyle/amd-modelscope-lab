"""Execute every published notebook end to end in mock mode and persist the outputs.

The activity page lists "all cells execute without errors" as a review criterion,
so the notebooks shipped to ModelScope must carry execution_count and real output
instead of empty cells. Mock mode never touches the network and never spends quota.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

# Each notebook runs in an isolated copy of the project so that generated
# artifacts cannot leak into the real working tree.
NOTEBOOKS = [
    "notebooks/amd_model_api_benchmark.ipynb",
    "notebooks/adp_403_troubleshooting.ipynb",
    "notebooks/reasoning_token_budget.ipynb",
]


def build_workspace(tmp: Path) -> Path:
    """Build a throwaway tree that mimics the flattened ModelScope Gallery repo."""
    work = tmp / "project"
    work.mkdir(parents=True, exist_ok=True)
    # Gallery flattens uploads: modules land in the repo root, no src/, no pyproject.
    for module in (ROOT / "src" / "amd_lab").glob("*.py"):
        shutil.copy2(module, work / module.name)
    shutil.copy2(ROOT / "requirements.txt", work / "requirements.txt")
    # Evidence files the notebooks read back by relative path.
    live = ROOT / "outputs/run-live-20261029-205044"
    for name in ("calls.jsonl", "manifest.json", "report.md", "summary.csv"):
        if (live / name).is_file():
            shutil.copy2(live / name, work / name)
    return work


def build_runner(work: Path) -> str:
    """Return a script that executes notebook cells in one shared namespace."""
    return f"""
import io, json, os, sys, traceback
from pathlib import Path

WORK = Path({str(work)!r})
sys.path.insert(0, str(WORK))
os.chdir(WORK)

# The notebook prints absolute paths; rewrite them to the gallery-relative form
# so the shipped notebook does not leak a machine-specific temp directory.
import re

_LEAK = re.compile(re.escape(str(WORK)) + r'[\\\\/]?')

class _Clean:
    def __init__(self, inner):
        self._inner = inner
    def write(self, text):
        return self._inner.write(_LEAK.sub('', text))
    def flush(self):
        return self._inner.flush()

# Read the notebook JSON from argv[1] and the cell list from stdin.
nb_path = Path(sys.argv[1])
nb = json.loads(nb_path.read_text(encoding="utf-8"))

namespace = {{"__name__": "__main__", "__file__": str(WORK / "notebook.ipynb")}}
results = []
for index, cell in enumerate(nb["cells"]):
    if cell["cell_type"] != "code":
        continue
    code = "".join(cell["source"])
    buffer = io.StringIO()
    old = sys.stdout
    sys.stdout = _Clean(buffer)
    try:
        exec(compile(code, f"<cell {{index}}>", "exec"), namespace)
        ok, err = True, ""
    except BaseException:
        ok, err = False, traceback.format_exc()
    finally:
        sys.stdout = old
    results.append({{"index": index, "ok": ok, "stdout": buffer.getvalue(), "error": _LEAK.sub('', err)}})

print(json.dumps(results, ensure_ascii=False))
"""


def execute(path: Path) -> tuple[bool, str]:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as raw:
        work = build_workspace(Path(raw))
        runner = work / "_runner.py"
        runner.write_text(build_runner(work), encoding="utf-8")
        staged = work / path.name
        staged.write_text(json.dumps(notebook, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(runner), str(staged)],
            cwd=work,
            capture_output=True,
            text=True,
            timeout=900,
            encoding="utf-8",
            env={
                "PYTHONPATH": str(work),
                "PYTHONIOENCODING": "utf-8",
                "MODELSCOPE_SDK_TOKEN": "",
                "AMD_LAB_CONFIRM_LIVE": "0",
                "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
                "PATH": os.environ.get("PATH", ""),
            },
        )
        if proc.returncode != 0:
            return False, f"runner failed: {proc.stderr.strip()[:300]}"
        try:
            results = json.loads(proc.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return False, f"runner produced no result: {proc.stdout[:200]}"

        counter = 0
        for entry in results:
            cell = notebook["cells"][entry["index"]]
            counter += 1
            if not entry["ok"]:
                return False, f"cell {counter} raised: {entry['error'].strip()[:300]}"
            cell["execution_count"] = counter
            outputs = []
            if entry["stdout"]:
                outputs.append(
                    {"name": "stdout", "output_type": "stream", "text": [entry["stdout"]]}
                )
            cell["outputs"] = outputs
    path.write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    return True, f"{counter} cells executed"


def main() -> int:
    failures = []
    for relative in NOTEBOOKS:
        path = ROOT / relative
        if not path.is_file():
            failures.append(f"{relative}: missing")
            continue
        ok, detail = execute(path)
        print(f"{'OK  ' if ok else 'FAIL'} {relative}: {detail}")
        if not ok:
            failures.append(f"{relative}: {detail}")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
