# Platelet

Your browser agent clicks **Save**. A button and status label change. Sending another full screenshot repeats almost everything the agent has already seen.

**Platelet compares PNGs and tracks the screen your agent last saw.** Give the agent a small image of the changed areas and a JSON map showing where they belong on the previous screen. Keep the full frame available if the agent needs more context.

[![Watch the Platelet demo](docs/demo.gif)](https://raw.githubusercontent.com/isaacadams/platelet/main/docs/demo.mp4)

[Watch with sound · 24 seconds · 1080p](https://raw.githubusercontent.com/isaacadams/platelet/main/docs/demo.mp4) · [Made with Bloodshot](docs/bloodshot/) · [Transcript](docs/demo.vtt) · [Reproduce the 80.8% pixel reduction](examples/marrow/)

## Stateful sessions

```sh
./platelet encode session before.png first.png > first.json
./platelet encode session after.png update.png > update.json
```

Let Platelet create the session directory or use an existing private directory (mode 0700, no symlink). It stores the last screen there.

The Blood CLI sends a full first image, then packed patches and optional scroll coordinates. An empty regions list means no PNG. Use `--refresh` whenever the agent loses its baseline. Exact RGBA comparison is the default.

[Session format, options and parity checklist](docs/agent.md) · [Optional Python adapter](agent/) for live capture, MCP, Cua, replay and model-specific cost estimates. The adapter depends on pframes 0.2.0 and replaces its tile detector with Blood.

The [pinned upstream compatibility run](https://github.com/isaacadams/platelet/actions/runs/51676058695) passed 472 tests with the shared Blood detector and pframes integrations. The standalone CLI has a different interface.

## AI task results

On six Excalidraw questions at 768 × 480, Qwen3-VL-2B used 3,749 total tokens with Platelet, 3,825 with pframes and 4,851 with full screenshots. **Accuracy was lower with Platelet** at 2/6 correct, versus 3/6 with pframes and 4/6 with full screenshots. At 384 × 240 the full images used the fewest tokens. Use a fresh full frame when a decision needs spatial context.

[See all 36 attempts, scoring, time and cost assumptions](benchmarks/ai/)

## Compared with pframes

The video compares [AI task results](benchmarks/ai/). The historical comparison below uses the [170367f build](https://github.com/isaacadams/platelet/tree/170367feb421c38cb1a08bad71441cbd90ae622a). See the [follow-up audit](AUDIT.md) for feature gaps, fixes and new performance measurements.

On 42 Excalidraw frames, both Platelet and pframes configured for exact output reconstructed every frame pixel for pixel. Preparing each update took **13.11 ms with Platelet** and **71.08 ms with pframes** on our machine. Platelet sent more coordinate text. On a second sequence with scrolling and large changes, default pframes sent fewer pixels than Platelet and differed from the original on one frame.

[See both workloads, settings, raw timings and reproduction steps](benchmarks/). These measurements cover local image processing. Model costs depend on how your agent sends the images.

## Build and try

Use [Blood 0.0.22](https://github.com/anomalyco/blood/releases/tag/v0.0.22) with Clang 16 or newer. The first build needs network access for the pinned Blood image package. Tested on Linux x86-64.

```sh
blood pkg fetch
blood check
blood test
blood build -o platelet
./platelet --help
python3 examples/demo.py demo
```

The demo uses Python's standard library to create two synthetic checkout screens in a **new** directory. Compare `demo/before.png`, `demo/after.png`, `demo/changes.png` and `demo/map.json`.

| Measured on the demo | Dimensions | Pixels |
| --- | --- | ---: |
| Full second frame | 960 × 640 | 614,400 |
| Packed changes | 256 × 128 | 32,768 |

That's **94.7% fewer pixels** in this deliberately sparse example, including atlas padding. Model billing depends on resizing, tiling, caching and follow-up requests. The [AI task comparison](benchmarks/ai/) measures model usage on a separate Excalidraw recording.

## Use with an agent

Start with a full observation. Keep successive PNGs at the same viewport size and scale, and use a fresh output path for each call. These examples use the demo files.

```sh
./platelet diff demo/before.png demo/after.png changes.png > changes.json
./platelet focus demo/after.png 32 480 256 160 context.png > context.json
./platelet pack review.png changes.png context.png > review.json
```

- **diff BEFORE AFTER OUT** compares decoded RGBA8 pixels in 64 × 64 tiles. It joins adjacent changed tiles into row runs and vertically merges matching runs. Extensive fragmentation or a packed area at least as large as the frame triggers a full-frame fallback. An existing output path is rejected even if nothing changed. Identical frames with a fresh output path produce an empty regions list, zero output dimensions and **no PNG**.
- **focus INPUT X Y WIDTH HEIGHT OUT** extracts an in-bounds rectangle at native resolution.
- **pack OUT INPUT...** assembles whole PNGs in input order. A shelf layout tries multiple row widths and prefers smaller areas, breaking ties toward a more square shape. Packing can add transparent padding.
- The PNG commands print JSON to stdout. Errors go to stderr and return status 2. All image dimensions are in physical pixels. A sample workflow for agent tools is in [SKILL.md](skills/platelet/SKILL.md).

### Reading the map

For `diff`, the report describes the second frame only. For `pack`, `input` is the zero-based position of the source PNG after the output path. For `focus` and `diff`, `input` is zero.

```json
{
  "mode": "diff",
  "source_pixels": 614400,
  "output_pixels": 32768,
  "width": 256,
  "height": 128,
  "regions": [
    {"input": 0, "x": 832, "y": 0, "w": 64, "h": 64, "atlas_x": 0, "atlas_y": 0},
    {"input": 0, "x": 64, "y": 512, "w": 192, "h": 128, "atlas_x": 64, "atlas_y": 0}
  ]
}
```

An atlas point `(u, v)` inside a region maps to `(x + u - atlas_x, y + v - atlas_y)` in its source image. The origin is the top left. Right and bottom edges are exclusive. Ignore points outside the regions. To reconstruct the second frame, copy each rectangle onto the baseline at its original coordinates, replacing all four channels.

## Limits and verification

Use trusted local PNGs in a private directory. Inputs must be regular files of at most 256 MiB each. The decoder limits each image to 32 million pixels. New PNGs are private to the current user. Pack accepts up to 128 inputs totaling at most 32 million pixels. Outputs have the same pixel limit. PNG metadata and color profiles are discarded. Changes to an entire layout, scrolling or animation can require a full refresh. Request the full image whenever the agent needs more context.

Platelet is an explicit CLI. Capture screenshots in your existing browser or desktop tools and pass the files to the commands above. The standalone session command reports offline estimates. No automatic hooks are installed.

```sh
blood test
python3 examples/check.py
# Optional randomized, pixel-for-pixel reconstruction checks with Pillow installed
python3 tests/reconstruct.py
python3 tests/workflows.py
python3 tests/session.py
```
