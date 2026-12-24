# Reproduce the video measurement

These two 780 × 493 PNGs were captured by [Retina](https://github.com/isaacadams/retina) before and after clicking Save sample on a [local demo page](https://github.com/isaacadams/retina/tree/main/examples/marrow). Run this from the Platelet repository root after building. Use a fresh output path.

```sh
./platelet diff examples/marrow/before.png examples/marrow/after.png changes.png
```

The button and top-right status changed. Platelet emits two regions with their source coordinates and packs them into 384 × 192 pixels including padding. The reduction relative to resending the second frame is 1 − 73,728 / 384,540 = 80.8%. The first frame and JSON map are separate. This measures image area alone. Other viewports and changes will give different results.
