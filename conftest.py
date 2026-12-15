"""pytest: make the repo root importable (vision, backend, context, server, shared, analysis)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for p in (ROOT, ROOT / "shared", ROOT / "gesture", ROOT / "context", ROOT / "server"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
