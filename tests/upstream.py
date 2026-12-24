"""Use a pinned pframes checkout to exercise its tests with Blood tile detection."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

root = Path(__file__).resolve().parents[1]
reference = Path(sys.argv[1]).resolve()
revision = subprocess.check_output(["git", "-C", reference, "rev-parse", "HEAD"], text=True).strip()
if revision != "631413403ee91f0188fafd5128b622246f37c61b":
    raise SystemExit("expected the pinned pframes revision")
sys.path[:0] = [str(root / "agent"), str(reference / "src"), str(reference)]
os.environ["PLATELET_BIN"] = str(root / "platelet")
from platelet_agent import install

install()
raise SystemExit(pytest.main(["-q", "-ra", "-p", "no:cacheprovider", str(reference / "tests"), *sys.argv[2:]]))
