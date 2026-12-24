"""Reproducible synthetic checkout frames. No third-party dependencies."""
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

EXE = Path(__file__).resolve().parents[1] / "platelet"


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data)))


def fixture(path, changed):
    width, height = 960, 640
    rows = [bytearray.fromhex("f5f6f8" * width) for _ in range(height)]

    def box(x, y, w, h, color):
        for row in rows[y:y+h]:
            row[3*x:3*(x+w)] = bytes.fromhex(color) * w

    box(0, 0, width, 64, "1b2334")
    box(32, 20, 160, 24, "ffffff")
    box(840, 20, 36, 24, "56e5ad" if changed else "ff7766")
    box(64, 96, 832, 432, "ffffff")
    for i in range(5):
        y = 128 + i * 80
        box(96, y, 48, 48, "ced6e3")
        box(160, y + 4, 160 + 45 * i, 12, "2f394e")
        box(160, y + 30, 84, 10, "8896ab")
        box(744, y + 12, 88, 20, "2f394e")
    box(72, 552, 168, 48, "087254" if changed else "ac324c")
    raw = b"".join(b"\0" + row for row in rows)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(
        ">IIBBBBB", width, height, 8, 2, 0, 0, 0
    )) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def demo(folder):
    folder.mkdir()
    before, after = folder / "before.png", folder / "after.png"
    fixture(before, False)
    fixture(after, True)
    result = subprocess.check_output([EXE, "diff", before, after, folder / "changes.png"])
    (folder / "map.json").write_bytes(result)
    print(json.dumps(json.loads(result), indent=2))


if __name__ == "__main__":
    demo(Path(sys.argv[1] if len(sys.argv) > 1 else "demo"))
