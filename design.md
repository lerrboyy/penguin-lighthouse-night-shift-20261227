# Design — The Penguin on the Night Shift at the Tiny Lighthouse

One-glance gag: the lighthouse is barely taller than its keeper. The penguin
still needs a stack of books to stand on tiptoes and reach the lamp crank,
one flipper cranking, the other holding a steaming mug of cocoa. It wears a
droopy nightcap — it would rather be asleep, but the lamp stays lit.

Composition (1024x1024, bold silhouettes, warm-vs-blue contrast):
- Deep navy gradient night sky, seeded stars, crescent moon top-left.
- Tiny red-and-white striped lighthouse centre-right on a dark rock island:
  tapered tower, gallery, warm glowing lamp room, red conical roof, small
  door and window.
- Penguin centre-left, nearly the lighthouse's height: round dark body,
  white belly/face, orange beak and feet, sleepy half-lidded eyes, droopy
  nightcap with pompom, scarf. Feet on tiptoes atop a stack of three books.
- One flipper stretched up-right to the crank wheel on the tower; the other
  holds a red cocoa mug with curling steam.
- Soft golden beam sweeping right from the lamp across the sea to two small
  boats with drooping sails; pale "Z" shapes drift up from the boats — the
  lamp is keeping sleepy boats safe.
- Gentle sea with horizontal wave dashes and golden/moonlight reflections.

Technique: pure Python stdlib. Hand-written scanline rasterizer (spans,
ellipses, polygons, thick lines, alpha blends) into an RGB framebuffer at
2x supersampling, box-downscaled to 1024x1024 for anti-aliased edges, then
encoded as PNG with a hand-written zlib/struct encoder. Deterministic
(seeded stars), no fonts, no PIL/numpy, output well under 1 MiB.
