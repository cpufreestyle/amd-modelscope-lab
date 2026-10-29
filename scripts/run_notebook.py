"""Execute all code cells from the Gallery notebook in one namespace.

This is a lightweight CI check for environments without a Jupyter kernel.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    path = Path("notebooks/amd_model_api_benchmark.ipynb")
    notebook = json.loads(path.read_text(encoding="utf-8"))
    namespace: dict = {"__name__": "__main__"}
    for index, cell in enumerate(notebook["cells"], start=1):
        if cell.get("cell_type") != "code":
            continue
        source = "".join(cell.get("source", []))
        print(f"--- cell {index} ---")
        exec(compile(source, f"{path}:cell{index}", "exec"), namespace)
    print("notebook cells executed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
