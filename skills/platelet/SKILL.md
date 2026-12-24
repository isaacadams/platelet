---
name: platelet
description: Compare successive PNG screenshots, inspect a crop, or pack screenshots for visual review with original coordinates.
---

Use the platelet executable on PATH. Work in a private temporary directory with a new output filename per call. Keep the JSON on stdout with its image. Screenshots can contain private data.

1. Start with a full screenshot and retain its path. After a UI action, capture a second PNG using the same viewport and scale.
2. Run `platelet diff before.png after.png delta.png`. On success, read the JSON. If regions is empty, skip image loading. A pixel match alone cannot confirm a backend action.
3. Review delta.png with the previous frame as context. Each region starts at (atlas_x, atlas_y) in the packed image and (x, y) in the source. For a point (u, v) inside that region, the source pixel is (x + u - atlas_x, y + v - atlas_y). Ignore padding. Account for browser scaling before using these coordinates.
4. For more context, run `platelet focus after.png 0 0 320 180 detail.png` with an in-bounds rectangle. Refresh the full frame after navigation, resizing, a failed diff, or any uncertainty about layout. Use the latest full PNG as the next baseline.

To review several PNGs together, run `platelet pack sheet.png first.png second.png`. Match each region's zero-based input index to the original input order. Packing can add padding. Pixel counts do not predict exact model billing.

For a series of actions, use `platelet encode SESSION INPUT.png NEW.png` each time. The session stores a full screen in a private directory. Deliver the JSON text and, if regions exist, the PNG. For a shift, move the old rectangle vertically by dy (positive down) before applying any patches. Keep all other pixels. Use --refresh whenever an observation was lost or the previous state is uncertain. See docs/agent.md for options and privacy guidance.
