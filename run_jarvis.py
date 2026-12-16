#!/usr/bin/env python3
"""Launch the J.A.R.V.I.S plasma interface from the project root."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
CORE_DIR = PROJECT_ROOT / "jarvis_core"

for path in (PROJECT_ROOT, CORE_DIR):
    value = str(path)
    if value not in sys.path:
        sys.path.insert(0, value)

from jarvis_plasma import main

if __name__ == "__main__":
    main()
