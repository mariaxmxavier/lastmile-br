"""Pytest setup: put every service's ``src`` folder on the import path."""

import sys
from pathlib import Path

SERVICES = Path(__file__).resolve().parent
for src in sorted(SERVICES.glob("*/src")):
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
