"""The disc in rom/ is the pinned dump (skipped on a clone without the disc)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check

if not (ROOT / "rom").is_dir():
    print("test_rom: no rom/, skipped")
    sys.exit(0)
check()
print("test_rom ok")
