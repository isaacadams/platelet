"""Linux release comparison. Supply paths to old and new executables."""

import tempfile
import os, sys, time, random, json
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit("usage: python3 profile_cli.py OLD NEW")
executables = dict(zip(("old", "new"), map(os.path.abspath, sys.argv[1:])))
workdir = tempfile.TemporaryDirectory()
os.chdir(workdir.name)
Path("logs").mkdir(mode=0o700)
from PIL import Image, ImageDraw
from random import Random

r = Random(342)
for name, size in [("hd", (1920, 1080)), ("uhd", (3840, 2160))]:
    im = Image.new("RGBA", size, (48, 58, 65, 255))
    im.save(name + ".png")
    d = ImageDraw.Draw(im)
    d.rectangle((64, 257, 112, 280), fill="#ee4122")
    im.save(name + "-tiny.png")
    im.paste("#771166", (0, 0, *size))
    im.save(name + "-full.png")
    for x in range(0, size[0], 128):
        for y in range(0, size[1], 128):
            d.point((x, y), "#123456")
    im.save(name + "-dots.png")
im = Image.frombytes("RGBA", (1280, 800), r.randbytes(1280 * 800 * 4))
im.save("noise.png")
for i in range(8):
    im.crop((0, 0, 512, 512)).save(f"{i}.png")
tests = {
    "identical": "diff hd.png hd.png out.png",
    "sparse": "diff uhd.png uhd-tiny.png out.png",
    "full": "diff uhd.png uhd-full.png out.png",
    "fragmented": "diff uhd-full.png uhd-dots.png out.png",
    "noise": "diff noise.png noise.png out.png",
    "focus": "focus uhd.png 256 256 3120 1600 out.png",
    "pack": "pack out.png " + " ".join(f"{i}.png" for i in range(8)),
    "bad-output": "diff uhd.png uhd-tiny.png hd.png",
}
out = os.open("/dev/null", os.O_WRONLY)
rng = random.Random(639)
for app, work in [("platelet", tests)]:
    for case, cmd in work.items():
        rows = {v: [] for v in executables}
        for i in range(-1, int(os.getenv("N", "11"))):
            for v in rng.sample(list(rows), len(rows)):
                exe = executables[v]
                Path("out.png").unlink(missing_ok=True)
                before = set(Path("logs").glob("*"))
                t = time.perf_counter_ns()
                pid = os.posix_spawn(
                    exe,
                    [exe, *cmd.split()],
                    os.environ,
                    file_actions=[(os.POSIX_SPAWN_DUP2, out, k) for k in (1, 2)],
                )
                _, rc, usage = os.wait4(pid, 0)
                ms = (time.perf_counter_ns() - t) * 1e-6
                assert os.waitstatus_to_exitcode(rc) == (
                    2 if case == "bad-output" else 0
                ), (cmd, rc)
                for f in set(Path("logs").glob("*")) - before:
                    f.unlink()
                if i >= 0:
                    rows[v].append([round(ms, 3), usage.ru_maxrss])
        print(json.dumps(dict(app=app, case=case, runs=rows)), flush=True)
