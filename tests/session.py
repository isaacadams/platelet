"""Rebuild a stateful sequence from the on-wire map alone."""
import json
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

EXE = Path(__file__).resolve().parents[1] / "platelet"


def send(folder, index, img, *options):
    inp, out = folder / f"in-{index}.png", folder / f"out-{index}.png"
    img.save(inp)
    reply = json.loads(subprocess.check_output([
        EXE, "encode", folder / "state", inp, out, *map(str, options)]))
    assert bool(reply["regions"]) == out.exists()
    assert reply["image_tokens"] == ((reply["width"] + 27) // 28) * ((reply["height"] + 27) // 28)
    assert reply["text"]
    return reply, out


def apply(prev, reply, out):
    if reply["kind"] == "keyframe":
        return Image.open(out).convert("RGBA")
    motion = reply["shift"]
    if motion["dy"]:
        x, y = motion["x"], motion["y"]
        old = prev.crop((x, y, x + motion["w"], y + motion["h"]))
        prev.paste(old, (x, y + motion["dy"]))
    if reply["regions"]:
        atlas = Image.open(out).convert("RGBA")
        for region in reply["regions"]:
            x, y = region["atlas_x"], region["atlas_y"]
            crop = atlas.crop((x, y, x + region["w"], y + region["h"]))
            prev.paste(crop, (region["x"], region["y"]))
    return prev


def sequence(folder):
    rng = random.Random(44)
    img = Image.frombytes("RGBA", (401, 289), rng.randbytes(401*289*4))
    prev = None
    total = 0
    for i in range(36):
        if i in (1, 2):
            dy = -37 if i == 1 else 22
            img.paste(img.crop((92, 48, 401, 248)), (92, 48 + dy))
        elif i > 3:
            x, y = rng.randrange(392), rng.randrange(272)
            ImageDraw.Draw(img).rectangle((x, y, x + 8, y + 14), (90, i, 220, 255))
        reply, out = send(folder, i, img)
        assert reply["step"] == i + 1
        total += reply["image_tokens"] + reply["text_tokens"]
        assert reply["total_tokens"] == total
        prev = apply(prev, reply, out)
        assert prev.tobytes() == img.tobytes(), i
        if i in (1, 2):
            assert reply["shift"]["dy"] == dy and reply["kind"] == "delta"
        if i == 3:
            assert reply["kind"] == "unchanged"
        if i == 30:
            assert reply["reason"] == "periodic refresh"
    assert send(folder, 36, img, "--context-start", 32)[0]["reason"] == "context dropped"
    assert send(folder, 37, img, "--refresh")[0]["reason"] == "requested"
    scaled, out = send(folder, 38, img, "--max-side", 200)
    assert scaled["source_width"] == 401 and Image.open(out).size == (200, 144)
    assert scaled["kind"] == "keyframe"
    assert send(folder, 39, img, "--max-side", 200)[0]["kind"] == "unchanged"
    with ThreadPoolExecutor(4) as pool:
        steps = list(pool.map(lambda i: send(folder, i, img)[0]["step"], range(40, 48)))
    assert sorted(steps) == list(range(41, 49))


def drift(folder):
    # Repeated changes smaller than the individual threshold must accumulate.
    opts = ["--peak", 64, "--mean", 1.5]
    for i in range(3):
        img = Image.new("RGB", (512, 512), (0, 0, 0))
        ImageDraw.Draw(img).rectangle((0, 0, 15, 15), (i, 0, 0))
        obs, _ = send(folder, i, img, *opts)
        assert obs["kind"] == ["keyframe", "unchanged", "delta"][i]
    assert send(folder, 3, img, "--max-chain", 1)[0]["reason"] == "chain limit"
    state = folder / "state" / "belief.rgba"
    state.write_bytes(b"truncated")
    failed = subprocess.run([EXE, "encode", state.parent, folder / "in-3.png", folder / "stale.png"],
                            capture_output=True)
    assert failed.returncode == 2 and not (folder / "stale.png").exists()


for check in (sequence, drift):
    with TemporaryDirectory() as directory:
        check(Path(directory))
print("Session checks passed")

with TemporaryDirectory() as temp:
    root = Path(temp)
    state = root / "state"
    src = root / "in-0.png"
    _, first = send(root, 0, Image.new("RGB", (32, 32)))
    output = root / "update.png"
    subprocess.run([EXE, "focus", src, "0", "0", "16", "16", output],
                   check=True, capture_output=True, umask=0o022)
    for file in (first, output, state / "belief.rgba", state / "session.lock"):
        assert not file.stat().st_mode & 0o077

    def reject(directory):
        target = root / "unexpected.png"
        result = subprocess.run([EXE, "encode", directory, src, target],
                                capture_output=True, timeout=5)
        assert result.returncode != 0 and not target.exists(), result

    state.chmod(0o755)
    reject(state)
    state.chmod(0o700)
    alias = root / "alias"
    alias.symlink_to(state)
    reject(alias)
    belief = state / "belief.rgba"
    saved = belief.rename(root / "saved")
    belief.symlink_to(saved)
    reject(state)
    belief.unlink()
    with belief.open("wb") as f:
        f.truncate(128_004_098)
    reject(state)
