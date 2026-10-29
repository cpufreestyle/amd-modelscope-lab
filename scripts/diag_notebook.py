"""Ad hoc diagnostic: run one notebook's cells in-process and report the first failure."""

from __future__ import annotations

import io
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
    with tempfile.TemporaryDirectory() as raw:
        work = Path(raw) / "project"
        work.mkdir()
        shutil.copytree(root / "src", work / "src")
        shutil.copy2(root / "pyproject.toml", work / "pyproject.toml")
        shutil.copy2(root / "requirements.txt", work / "requirements.txt")
        for item in ("outputs/run-live-20261029-205044", "outputs/run-browser-20261029-180401"):
            source = root / item
            if source.is_dir():
                (work / "outputs").mkdir(parents=True, exist_ok=True)
                shutil.copytree(source, work / item, dirs_exist_ok=True)
        namespace = {"__name__": "__main__"}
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
                log.write(traceback.format_exc())
                break
            finally:
                sys.stdout = previous
            log.write(f"CELL {index} OK: {buffer.getvalue()[:200]!r}\n")
    print(log.getvalue())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
