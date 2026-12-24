"""Reconstruct randomized RGBA edits from the packed regions. Requires Pillow."""
import json
import random
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

EXE = Path(__file__).resolve().parents[1] / "platelet"


def round_trip(folder, rng, edits):
    w, h = rng.randint(10, 550), rng.randint(10, 550)
    original = Image.new("RGBA", (w, h), (30, 20, 5, 80))
    edited = original.copy()
    brush = ImageDraw.Draw(edited)
    for _ in range(edits):
        x, y = rng.randrange(w), rng.randrange(h)
        brush.rectangle([x, y, x + rng.randrange(16), y + rng.randrange(32)],
                        (200, 44, 4, 255))
    a, b, out = folder / "a.png", folder / "b.png", folder / f"{edits}.png"
    original.save(a)
    edited.save(b)
    report = json.loads(subprocess.check_output([EXE, "diff", a, b, out]))
    if not edits:
        assert not report["regions"] and not out.exists()
        return
    atlas = Image.open(out).convert("RGBA")
    assert report["output_pixels"] == atlas.width * atlas.height <= w * h
    for r in report["regions"]:
        x, y = r["atlas_x"], r["atlas_y"]
        patch = atlas.crop((x, y, x + r["w"], y + r["h"]))
        original.paste(patch, (r["x"], r["y"]))
    assert original.tobytes() == edited.tobytes(), edits


if __name__ == "__main__":
    rng = random.Random(247)
    with TemporaryDirectory() as directory:
        for count in range(50):
            round_trip(Path(directory), rng, count)
    print("50 randomized diff reconstructions passed")
