"""Exact-image checks inspired by the pframes 0.2.0 encoder and atlas tests."""

import json
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

EXE = Path(__file__).resolve().parents[1] / "platelet"


def run(*args):
    return json.loads(subprocess.check_output([EXE, *map(str, args)]))


def unpack(report, path, sources, canvases):
    with Image.open(path) as png:
        sheet = png.convert("RGBA")
    assert sheet.size == (report["width"], report["height"])
    assert sheet.width * sheet.height == report["output_pixels"]
    occupied = Image.new("1", sheet.size)
    for r in report["regions"]:
        index = r["input"]
        source = sources[index]
        x, y, w, h = (r[k] for k in ("x", "y", "w", "h"))
        u, v = r["atlas_x"], r["atlas_y"]
        assert 0 < w <= source.width - x and 0 < h <= source.height - y
        assert 0 <= u <= sheet.width - w and 0 <= v <= sheet.height - h
        box = (u, v, u + w, v + h)
        assert occupied.crop(box).getbbox() is None
        occupied.paste(1, box)
        patch = sheet.crop(box)
        assert patch.tobytes() == source.crop((x, y, x + w, y + h)).tobytes()
        canvases[index].paste(patch, (x, y))


def check_chain(root):
    rng = random.Random(236)
    frame = Image.new("RGBA", (1281, 801), (12, 23, 34, 0))
    state = frame.copy()
    for step in range(32):
        frame.save(root / "a.png")
        if step == 10:
            # Scroll only the content area, leaving a fixed sidebar.
            frame.paste(frame.crop((152, 65, 1281, 801)), (152, 0))
        elif step == 15:
            draw = ImageDraw.Draw(frame)
            for i in range(459):
                draw.point((53 * i % 1260, 97 * i % 780), (5, 6, 7, 255))
        elif step == 20:
            frame.paste((255, 0, 0, 0), (0, 0, 1281, 801))
        elif step % 7:
            for x, y in [
                (63, 64),
                (1280, 800),
                (rng.randrange(1281), rng.randrange(801)),
            ]:
                px = list(frame.getpixel((x, y)))
                px[step % 4] ^= 1
                frame.putpixel((x, y), tuple(px))
        frame.save(root / "b.png")
        out = root / f"step{step}.png"
        report = run("diff", root / "a.png", root / "b.png", out)
        assert len(report["regions"]) <= 128
        if report["regions"]:
            unpack(report, out, [frame], [state])
        else:
            assert not out.exists() and report["output_pixels"] == 0
        assert state.tobytes() == frame.tobytes(), step


def check_pack(root):
    sizes = [(1, 2097), (4097, 1), (63, 65), (1, 1), (129, 127)]
    frames, paths = [], []
    for i, (w, h) in enumerate(sizes):
        image = Image.new("RGBA", (w, h), (i, 100, 14, 224))
        image.putpixel((w - 1, h - 1), (100, 23, 98, 0))
        path = root / f"input{i}.png"
        image.save(path)
        frames.append(image)
        paths.append(path)
        out = root / f"crop{i}.png"
        run("focus", path, w - 1, h - 1, 1, 1, out)
        with Image.open(out) as cropped:
            assert cropped.convert("RGBA").getpixel((0, 0)) == image.getpixel(
                (w - 1, h - 1)
            )
    state = [Image.new("RGBA", f.size) for f in frames]
    out = root / "packed.png"
    report = run("pack", out, *paths)
    unpack(report, out, frames, state)
    assert [f.tobytes() for f in state] == [f.tobytes() for f in frames]
    out = root / "limit.png"
    assert len(run("pack", out, *([paths[3]] * 128))["regions"]) == 128
    over = subprocess.run(
        [EXE, "pack", root / "over.png", *([paths[3]] * 129)], capture_output=True
    )
    assert over.returncode == 2 and not (root / "over.png").exists()


with tempfile.TemporaryDirectory() as tmp:
    check_chain(Path(tmp))
    check_pack(Path(tmp))
print("32-step RGBA chain, atlas layout, crop and input limit checks passed")

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    src = root / "huge.png"
    Image.new("RGB", (1, 1)).save(src)
    with src.open("ab") as file:
        file.truncate(268_435_457)
    for args in (["diff", src, src, root / "out.png"],
                 ["pack", root / "out.png", src],
                 ["tiles", "1", "1", "1", "1", "256", "0"]):
        result = subprocess.run([EXE, *args], input=bytes(6), capture_output=True, timeout=5)
        assert result.returncode != 0 and not (root / "out.png").exists(), args
