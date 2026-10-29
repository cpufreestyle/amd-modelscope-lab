"""Make the 403 notebook runnable from the top with no token configured."""

from __future__ import annotations

import json
from pathlib import Path


PATH = Path(__file__).resolve().parent.parent / "notebooks" / "adp_403_troubleshooting.ipynb"

OLD_HEAD = """import os
import requests

ENDPOINTS = {"""

NEW_HEAD = """import json
import os

import requests

# The endpoint table is defined unconditionally so the cells below can use it
# even when no ModelScope token is configured.
ENDPOINTS = {"""


def main() -> int:
    notebook = json.loads(PATH.read_text(encoding="utf-8"))
    changed = 0
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        if OLD_HEAD not in source:
            continue
        cell["source"] = (
            source.replace(OLD_HEAD, NEW_HEAD, 1).splitlines(keepends=True)
        )
        changed += 1
    if changed != 1:
        print(f"expected to patch exactly one cell, patched {changed}")
        return 1
    PATH.write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(f"patched {changed} cell in {PATH.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
