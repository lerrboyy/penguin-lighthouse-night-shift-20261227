# The Penguin on the Night Shift at the Tiny Lighthouse

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/lerrboyy/penguin-lighthouse-night-shift-20261227/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/leaderboard)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/lerrboyy/penguin-lighthouse-night-shift-20261227/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)

A procedural one-image entry: a penguin in a droopy nightcap works the night
shift at a lighthouse barely taller than itself. Standing on tiptoes on a
stack of books, it cranks the lamp with one flipper and holds a steaming mug
of cocoa in the other, keeping a warm golden beam lit for two sleepy boats
drifting past with drooping sails and rising "Z"s.

## How it works

Pure Python standard library only — no PIL, numpy, or fonts. `main.py`
contains a hand-written scanline rasterizer (spans, ellipses, polygons,
thick lines, alpha blends) that draws the scene into an RGB framebuffer at
2x supersampling, box-downscales it to 1024x1024 for anti-aliased edges,
and encodes the PNG itself with `zlib` + `struct`. The drawing is fully
deterministic (seeded stars and sparkle), so every run produces identical
bytes, well under the 1 MiB limit.

## Run

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=out python3 main.py   # writes ./out/entry.png instead
```

Output: `entry.png`, 1024x1024 PNG.
