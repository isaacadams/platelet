# How much does a screenshot update cost to prepare?

[AI task results, including follow-ups, elapsed time and cost assumptions](ai/)

The video compares [AI task results](ai/). The historical comparison below uses the [170367f build](https://github.com/isaacadams/platelet/tree/170367feb421c38cb1a08bad71441cbd90ae622a). See the [follow-up audit](../AUDIT.md) for feature gaps, fixes and new performance measurements.

On the 42-frame Excalidraw recording bundled with [pframes 0.2.0](https://pypi.org/project/pframes/0.2.0/), Platelet took **13.11 ms per update**. The pframes configuration that reproduced every frame took **71.08 ms**. Platelet produced more text metadata. On our second sequence, default pframes sent the fewest pixels and missed one exact match.

| Sequence | Tool | ms/update | Exact RGB frames | Pixels saved | PNG bytes | Text bytes |
|---|---|---:|---:|---:|---:|---:|
| Excalidraw | Platelet | 13.11 | 42/42 | 85.42% | 438,527 | 17,848 |
| Excalidraw | pframes exact | 71.08 | 42/42 | 79.82% | 610,329 | 4,314 |
| Excalidraw | pframes default | 70.26 | 25/42 | 85.39% | 536,550 | 3,026 |
| Mixed | Platelet | 20.47 | 16/16 | 53.31% | 3,471,290 | 4,731 |
| Mixed | pframes exact | 95.21 | 16/16 | 41.97% | 3,499,186 | 818 |
| Mixed | pframes default | 111.26 | 15/16 | 63.53% | 3,318,425 | 1,101 |

## Method

All inputs were 1280 × 800 RGB. Mixed includes repeated frames, tiny changes, scrolling text and full replacements. Pixel savings compare total image area, including the first full frame and padding, with sending every screenshot in full. Platelet passes the initial frame through. Text is counted separately. The Marrow demo in the first half of the video is a separate example.

The validation pass pastes updates onto the last image and compares bytes. Even a single changed pixel counts as a mismatch. Default pframes allows approximation. On scroll events we used its own belief image as a starting point, so that check does not independently validate scroll instructions. The exact configuration enables atlas packing, disables scrolling and sets both belief thresholds to zero. Only trial −1 scores reconstruction.

Five shuffled runs after validation, reporting the median of per-run mean transition times. Linux x86-64, Xeon Platinum 8573C cloud host, one pinned logical CPU, warm file cache, Blood 0.0.22 release build with Clang 19. Each Platelet CLI invocation reads both PNGs, writes any patch and returns JSON parsed by the harness. Python keeps the pframes encoder alive, reads one new PNG per update and saves its images via Pillow. Both timings include writes and exclude the first frame. Codecs and process models differ. This measures two local workflows. It does not measure model tokens, task accuracy, network latency or money saved.

## Reproduce

From the benchmarks directory, run `python3 stats.py` to summarize the saved run. The printed columns are sequence, tool, percent saved, mismatches, PNG bytes, text bytes and milliseconds. [Raw measurements](vision.jsonl) include each transition. To rerun on Linux with Python 3.12, start at the project root and choose an available CPU number.

```sh
blood pkg fetch
blood build --release -o platelet
scratch=$(mktemp -d)
cp platelet benchmarks/*.py "$scratch/"
cd "$scratch"
python3 -m pip install --target pf --no-deps pframes==0.2.0 Pillow==13.0.0 numpy==2.3.5
PYTHONPATH=pf taskset -c 1 python3 vision.py
python3 stats.py
```
