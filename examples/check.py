"""End-to-end CLI checks. Run after blood build -o platelet."""
import json
import subprocess
import tempfile
from pathlib import Path

from demo import EXE, fixture


def run(*args, ok=True):
    result = subprocess.run([EXE, *map(str, args)], capture_output=True, text=True)
    if not ok:
        assert result.returncode == 2 and result.stderr
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    a, b = root / "a.png", root / "b.png"
    fixture(a, False)
    fixture(b, True)
    out = root / "out.png"
    assert run("diff", a, a, out)["regions"] == [] and not out.exists()
    run("diff", __file__, __file__, root / "invalid-pair.png", ok=False)
    result = run("diff", a, b, out)
    assert out.exists() and result["output_pixels"] == 32768
    assert [(r["x"], r["y"]) for r in result["regions"]] == [(832, 0), (64, 512)]
    existing = out.read_bytes()
    run("diff", a, b, out, ok=False)
    run("diff", a, a, out, ok=False)
    assert out.read_bytes() == existing
    link = root / "dangling.png"
    link.symlink_to(root / "missing.png")
    run("diff", a, b, link, ok=False)
    assert not (root / "missing.png").exists()
    run("diff", a, out, root / "mismatch.png", ok=False)
    crop = root / "crop.png"
    assert run("focus", b, 0, 0, 22, 33, crop)["output_pixels"] == 726
    run("focus", b, 959, 639, 2, 2, root / "bad.png", ok=False)
    run("focus", b, -1, 0, 1, 1, root / "bad.png", ok=False)
    result = run("pack", root / "packed.png", crop, crop)
    assert result["output_pixels"] == 1452
    assert [r["input"] for r in result["regions"]] == [0, 1]
    run("pack", root / "invalid.png", __file__, ok=False)
    print("Platelet CLI checks passed")
