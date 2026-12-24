"""Paired visual QA on a recorded Excalidraw session."""

from pathlib import Path
import tempfile, io, subprocess, json, time, sys, random
import pframes
from PIL import Image
from model import text, picture, solve, choice

exe = Path(sys.argv[1]).resolve()
frames = sorted(
    (Path(pframes.__file__).parent / "assets/demo/excalidraw").glob("*.png")
)
assert len(frames) == 42 and pframes.__version__ == "0.2.0"
cases = [
    (
        2,
        6,
        "Which shape appears on the canvas? A circle, B rectangle, C star, D triangle.",
        "B",
    ),
    (6, 8, "How many boxes are on the canvas now? A one, B three, C four, D two.", "D"),
    (
        8,
        10,
        "Where is the new box relative to the original pair? A below the left box, B above both, C right of both, D between them.",
        "A",
    ),
    (
        10,
        12,
        "What is added to the left of the upper left box? A star, B text, C arrow, D ellipse.",
        "C",
    ),
    (
        14,
        16,
        "In which direction does the newly added arrow point? A left, B up, C down, D right.",
        "C",
    ),
    (
        36,
        38,
        "What new shape is drawn at bottom right? A ellipse, B rectangle, C diamond, D triangle.",
        "A",
    ),
]


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def trial(pair, question, key, arm, root):
    paths = [root / f"{i}.png" for i in pair]
    for frame, path in zip(pair, paths):
        path.write_bytes(
            png(
                Image.open(frames[frame])
                .convert("RGB")
                .resize(
                    (768, 480) if "--large" in sys.argv else (384, 240),
                    Image.Resampling.LANCZOS,
                )
            )
        )

    def raw():
        return [picture(path.read_bytes()) for path in paths]

    start = time.monotonic()
    parts = [
        text(
            "Compare two successive Excalidraw views. The second can be a crop of changes. Ignore menus and toolbars."
        )
    ]
    if arm == "raw":
        parts += raw()
    elif arm == "platelet":
        for j, path in enumerate(paths):
            atlas = root / f"change{j}.png"
            r = json.loads(
                subprocess.check_output([exe, "encode", root / "session", path, atlas])
            )
            parts.append(text(r["text"]))
            if atlas.exists():
                parts.append(picture(atlas.read_bytes()))
    else:
        encoder = pframes.Encoder(
            pframes.Config(atlas=True, belief_max_err=0, belief_tile_mean_err=0)
        )
        for path in paths:
            obs = encoder.encode_bytes(path.read_bytes())
            parts.append(text(obs.describe()))
            for i, image in enumerate(obs.images()):
                if obs.labels():
                    parts.append(text(obs.labels()[i]))
                parts.append(picture(png(image)))
    prep = time.monotonic() - start
    result = solve(parts, question, raw)
    return dict(
        case=pair,
        arm=arm,
        evidence=[part["text"] for part in parts if part["type"] == "text"],
        key=key,
        correct=choice(result) == key,
        prep_s=round(prep, 4),
        seconds=round(time.monotonic() - start, 4),
        **result,
    )


rng = random.Random(938)
arms = ["platelet", "pframes", "raw"]
for i, (a, b, q, k) in enumerate(cases):
    if i % 3 == 0:
        rng.shuffle(arms)
    for arm in arms[i % 3 :] + arms[: i % 3]:
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(trial((a, b), q, k, arm, Path(tmp))), flush=True)
