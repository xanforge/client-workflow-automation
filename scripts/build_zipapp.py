#!/usr/bin/env python3
"""Build a single-file executable: dist/client-workflow-automation.pyz

Standard library only. Run it with:  python3 dist/client-workflow-automation.pyz --demo
"""
from __future__ import annotations

import shutil
import tempfile
import zipapp
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "dist" / "client-workflow-automation.pyz"


def main() -> Path:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp)
        shutil.copytree(ROOT / "src" / "client_workflow",
                        staging / "client_workflow",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (staging / "__main__.py").write_text(
            "from client_workflow.cli import main\n\n"
            "if __name__ == '__main__':\n"
            "    raise SystemExit(main())\n",
            encoding="utf-8",
        )
        if OUTPUT.exists():
            OUTPUT.unlink()
        zipapp.create_archive(staging, OUTPUT, interpreter="/usr/bin/env python3")
    OUTPUT.chmod(0o755)
    print(f"Built {OUTPUT} ({OUTPUT.stat().st_size} bytes)")
    return OUTPUT


if __name__ == "__main__":
    main()
