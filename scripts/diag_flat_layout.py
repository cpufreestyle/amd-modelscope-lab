"""Ad hoc diagnostic: replay a notebook in a flattened tree that mimics ModelScope."""

from __future__ import annotations

import io
import os
import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path


def main() -> int:
    target = Path(sys.argv[1])
    root = Path(__file__).resolve().parent.parent
    notebook = json.loads(target.read_text(encoding="utf-8"))
    log = io.StringIO()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as raw:
        work = Path(raw) / "gallery-root"
        work.mkdir()
        # ModelScope flattens uploaded files into the repo root: no src/, no pyproject.
        for module in (root / "src" / "amd_lab").glob("*.py"):
            shutil.copy2(module, work / module.name)
        shutil.copy2(root / "requirements.txt", work / "requirements.txt")
        # Evidence files the notebooks read back.
        shutil.copy2(
            root / "outputs/run-live-20261029-205044/calls.jsonl", work / "calls.jsonl"
        )
        shutil.copy2(
            root / "outputs/run-live-20261029-205044/manifest.json", work / "manifest.json"
        )
        shutil.copy2(root / "outputs/run-live-20261029-205044/report.md", work / "report.md")

        namespace = {"__name__": "__main__"}
        os.chdir(work)
        # Path.cwd() now resolves inside the flattened tree.
        namespace["__file__"] = str(work / "notebook.ipynb")
        log.write(f"cwd: {Path.cwd()}\n")
        for index, cell in enumerate(notebook["cells"]):
            if cell["cell_type"] != "code":
                continue
            code = "".join(cell["source"])
            buffer = io.StringIO()
            previous = sys.stdout
            sys.stdout = buffer
            try:
                exec(compile(code, f"<cell {index}>", "exec"), namespace)
            except BaseException:
                sys.stdout = previous
                log.write(f"CELL {index} FAILED\n")
                log.write(traceback.format_exc()[-900:])
                break
            finally:
                sys.stdout = previous
            log.write(f"CELL {index} OK: {buffer.getvalue()[:160]!r}\n")

    os.chdir(root)
    print(log.getvalue())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
