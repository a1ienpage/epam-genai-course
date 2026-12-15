"""Reuse the unchanged Module 3 package from the course repository."""

import sys
from pathlib import Path

MODULE3 = Path(__file__).resolve().parents[2] / "module-03"
if str(MODULE3) not in sys.path:
    sys.path.insert(0, str(MODULE3))
