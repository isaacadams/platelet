# Choosing a Platelet workflow

Use the standalone **Blood CLI** for exact PNG sessions and packed deltas. Use **platelet-agent** for integrations or pframes 0.2.0 wire compatibility. The adapter runs Platelet's Blood detector inside pframes. The two modes use different crop policies and session formats.

## Stateful Blood CLI

Build as described in the [README](../README.md). Start from a private working directory with two PNGs.

```sh
./platelet encode session before.png step1.png > step1.json
./platelet encode session after.png step2.png > step2.json
./platelet encode session after.png step3.png > step3.json
```

Take one observation at a time. Consume JSON only on exit code zero. Use a new output path each time. The CLI creates the session directory under an existing parent, serializes writers with a file lock, and atomically replaces a header plus one RGBA frame in `belief.rgba`. A 1920 × 1080 display needs about 8 MiB of persistent storage. The belief can include sensitive screen content. Delete the private session directory after use. Use a fresh directory to reset.

| Field | How to use it |
|---|---|
| `kind`, `step`, `base`, `reason` | A `keyframe` starts a chain. Each `delta` applies to the preceding reconstruction. An `unchanged` update keeps that image. |
| `shift` | For nonzero `dy`, copy the old rectangle `x,y,w,h` to `x,y+dy` before applying the PNG. Positive values move down. Leave the remainder intact. |
| `regions` | Copy each atlas rectangle to `x,y` in screen coordinates, replacing all four channels. An empty list means **no PNG**, including shift-only deltas. |
| `source_width`, `source_height` | Physical input dimensions. Map an agent point back by multiplying each coordinate by the corresponding source-to-screen size ratio. Account separately for desktop scaling. |
| `screen_width`, `screen_height` | Dimensions of the reconstructed agent frame. `width,height` are the outgoing PNG dimensions. |
| `text` | Compact description for the agent. Explain the shift convention before the first update. Send the accompanying PNG whenever regions are present. |
| `image_tokens`, `text_tokens`, `baseline_tokens` | Offline estimates. Count 28 px square patches rounded up per axis, and ASCII description length divided by 3.5 rounded up. Baseline is the full agent image. |
| `total_tokens`, `full_tokens` | Cumulative estimate for images plus descriptions versus full images. Excludes provider resizing, prompt context, caching, output and billing multipliers. |

Use `--refresh` after delivery failure or lost state. `--context-start N` refreshes if the earliest retained step is later than the base. The default `--interval 30` refreshes every 30 steps. Zero disables the interval. `--max-chain N` adds a delta count limit. Repeat options on each call.

By default all decoded RGBA pixels are preserved. `--max-side 1280` enables Lanczos downscaling. `--peak 64 --mean 1.5` permits bounded error against the image the agent received. The detector sends a 16 px tile if the maximum channel deviation exceeds 64 anywhere or the average per-pixel peak exceeds 1.5. The agent image updates only for transmitted areas and explicit shifts. Setting either error threshold to zero restores exact detection. `--patch 32` uses a 32 px grid for context and estimates.

Scroll voting uses distinct four-pixel runs and tests the residual against an unshifted baseline. Fixed panels may stay put. Repeated patterns may prevent a match. Exact residuals correct imperfect matches. Disable with `--no-scroll`. Dense changes, excessive fragmentation or an atlas over 70% of baseline patch cost trigger a keyframe.

## Optional agent interface

Install Python 3.10+, Git and the Blood binary. The integration pins [pframes 0.2.0 by Bryan Yao](https://github.com/PikaChewey/deltashot/tree/631413403ee91f0188fafd5128b622246f37c61b) under its [MIT license](../agent/LICENSE.pframes). This is a direct dependency. The adapter uses its private detector hook, so the pin matters. No upstream recordings or source trees are bundled.

```sh
python3 -m venv .cache/venv
. .cache/venv/bin/activate
python -m pip install './agent[desktop]'
export PLATELET_BIN="$PWD/platelet"
# Optional in-process kernel on Linux, avoiding a subprocess per detector call.
blood build platelet.mask_rgb --release --emit cdylib -o libplatelet.so
export PLATELET_LIBRARY="$PWD/libplatelet.so"
platelet-agent --help
platelet-agent demo --once --no-open
```

Only set the library path to a trusted build. Without it, the adapter pipes raw RGB arrays to `platelet tiles` and reads a binary mask. The command's help, subcommands, environment variables and MCP tools retain upstream naming. For an MCP client use the absolute path to `platelet-agent`, arguments `["mcp"]`, and an absolute `PLATELET_BIN` or `PLATELET_LIBRARY` in the client's environment. MCP actions can capture private data and interact with the actual desktop. Grant permissions only to trusted clients. Automated tests use a fake screen and fake input devices.

```python
from platelet_agent import Encoder, Config

encoder = Encoder(Config(atlas=True, tokenizer="openai"))
with open("before.png", "rb") as image:
    observation = encoder.encode_bytes(image.read())
print(observation.describe(), encoder.totals())
```

Use `from platelet_agent import install` then `install()` before using other pframes clients such as `pframes.integrations.cua.PFramesCallback`. That opt-in changes the pframes detector for the whole Python process. The regular Platelet Encoder subclass does not alter other clients.

## Parity checklist

| Capability | Blood executable | With optional adapter |
|---|---|---|
| Exact packed PNGs and crops | diff, pack, focus, encode | RGB in pframes' agent space |
| Stateful updates, refresh, context eviction, chain length, scaled frames and vertical scrolling | encode | Upstream encoder policies |
| Bounded tile detector | RGBA, exact default | Native RGB, upstream bounded defaults or legacy mode |
| Region padding, grid, grouping and cost fallback | Native four-region heuristic | Upstream configurable merge policies |
| Click conversion, zoom, time refresh, animation labeling, thumbnails, optional atlas | Dimensions and manual crop only | pframes APIs |
| Claude and OpenAI formatting, image tiers, price and caching models | Raw patch and text estimates only | pframes formatting and cost APIs |
| Screen capture, replay, dashboard, doctor, MCP and Cua | External capture required | pframes desktop and callback integrations |
| Replay reports, baselines, ablations, features, fidelity, GIF visualization | Separate Platelet benchmark scripts | pframes CLI |

The adapter delegates session logic, capture, actions, replay and model-specific formatting to pframes. The native CLI has its own independent session logic. Performance of one path cannot be inferred from the other.

## Reproducibility

Run `python tests/session.py` with Pillow for exact reconstruction, drift, scrolling, context refresh, multiple writers, scaling and corrupted state. Run `python tests/adapter.py` after adapter installation to compare 72 detector inputs with the upstream implementation. Run once per transport. The manual [compatibility workflow](../.github/workflows/compatibility.yml) checks both and runs the pinned upstream suite with the shared detector. It requires all 472 cases and rejects skips. Browser harness tests use test pages and fake clients. This does not measure real model performance.
