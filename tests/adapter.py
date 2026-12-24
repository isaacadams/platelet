"""Check both transports against pframes 0.2.0 on uneven, transparent and large inputs."""
import os
from pathlib import Path
import sys

import numpy as np
import pframes
from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "agent"))
os.environ.setdefault("PLATELET_BIN", str(root / "platelet"))
from platelet_agent import Config, Encoder

rng = np.random.default_rng(14)
cases = 0
for tile in (1, 16, 28):
    for detector in ("legacy", "bounded"):
        cfg = Config(tile=tile, detector=detector)
        for width, height in [(1, 1), (11, 28), (255, 191), (478, 549)]:
            frame = rng.integers(0, 256, (height, width, 3), dtype=np.uint8)
            next_frame = frame.copy()
            next_frame[::51, ::33] = 0
            for new in (frame, next_frame, next_frame[:, ::-1]):
                expected = pframes.Encoder(cfg)._changed_tiles(new, frame)
                actual = Encoder(cfg)._changed_tiles(new, frame)
                assert np.array_equal(expected, actual)
                cases += 1
before = Image.new("RGBA", (1280, 800), (110, 110, 110, 200))
after = before.copy()
after.putpixel((217, 455), (255, 0, 0, 255))
encoder = Encoder()
assert encoder.encode(before).kind == "keyframe"
assert encoder.encode(after).kind == "delta"
assert encoder.encode(after).kind == "nochange"
print(f"Passed {cases} mask comparisons and a three-step session")

gray = np.zeros((8, 8), dtype=np.uint8)
with np.testing.assert_raises(ValueError):
    Encoder()._changed_tiles(gray, gray)
