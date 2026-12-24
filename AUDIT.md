# Platelet and pframes 0.2.0

This is the historical audit of the pairwise CLI through 9f1bafd. See [current session and integration support](docs/agent.md) for the follow-up implementation.

At that revision Platelet handles local PNG pairs, crops and packed regions. A caller must store the previous image and apply the returned coordinates. pframes can track what an agent has seen, invalidate state, compensate for scrolling, tolerate controlled drift and map scaled coordinates. Platelet lacks those features, live capture, session replay, MCP and model-specific token estimates. Scrolling can require a full refresh.

## What the upstream tests exposed

The pinned [encoder cases](https://github.com/PikaChewey/deltashot/blob/631413403ee91f0188fafd5128b622246f37c61b/tests/test_encoder_api.py#L73), [state reconstruction](https://github.com/PikaChewey/deltashot/blob/631413403ee91f0188fafd5128b622246f37c61b/tests/test_codec.py#L39) and [packed layout](https://github.com/PikaChewey/deltashot/blob/631413403ee91f0188fafd5128b622246f37c61b/tests/test_p2_features.py#L153) informed independent CLI checks. The upstream Python API suite cannot run directly against this CLI.

- An isolated 129th dirty tile touching the right edge escaped the region cap. Both row endings now enforce the same full-frame fallback. A unit test exercises 128 and 129 runs.
- [Workflow checks](tests/workflows.py) reconstruct 32 successive RGBA updates including scattered changes, transparent pixels, scrolling beside a fixed panel and unchanged frames. They verify nonoverlapping placement, narrow images, crops and input limits. The 50 randomized reconstructions also passed.
- Rechecking the two [benchmark sequences](benchmarks/) produced exact RGB matches on 42/42 Excalidraw frames and 16/16 mixed frames, including each starting image.
- Identical compressed inputs up to 8 MiB now skip the second decode after validating the first. Larger files still decode twice. Full-frame output skips an extra canvas copy. Smaller regions use bulk row copies. Existing destinations fail before image decoding and output creation remains exclusive.

The next useful test would measure total pixels and correct clicks over a scrolling session with a stale baseline. Local latency alone cannot predict agent cost.

## Local performance measurements

Compared [170367f](https://github.com/isaacadams/platelet/commit/170367feb421c38cb1a08bad71441cbd90ae622a) with the fixes in this audit on Linux x86-64 with Blood 0.0.22 release builds. These are before/after measurements of Platelet alone. Each case used one warm-up per binary and 11 paired runs in randomized order pinned to one logical CPU. Times include process launch and file I/O with warm caches, with output discarded. Memory is median Linux wait4 peak RSS, subject to a roughly 10 MiB launcher floor. Small differences may be noise.

| Workload | Before ms | After ms | Before MiB | After MiB |
|---|---:|---:|---:|---:|
| Identical 1080p | 14.88 | 7.37 | 17.16 | 10.25 |
| Small 4K edit | 87.99 | 79.47 | 64.76 | 64.76 |
| Full 4K change | 183.79 | 142.20 | 65.51 | 64.74 |
| Scattered 4K edits | 171.99 | 136.58 | 65.51 | 64.74 |
| Identical random RGBA | 55.52 | 35.94 | 17.01 | 16.99 |
| 4K crop | 104.90 | 91.73 | 52.02 | 51.99 |
| Pack eight images | 72.10 | 62.16 | 19.35 | 19.37 |
| Reject existing output | 74.73 | 1.87 | 64.76 | 10.38 |

[Raw measurements](benchmarks/profile-results.jsonl) store each elapsed time in ms and peak RSS in KiB. Build each revision separately with blood build --release. Run the [harness](benchmarks/profile_cli.py) with paths to both executables, selecting an allowed CPU on your machine. Install Pillow first.

    N=11 taskset -c 1 python3 benchmarks/profile_cli.py /path/to/old /path/to/new
