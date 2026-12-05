# Strategy — Draw the Cutest Puppy

Goal: the single cutest puppy image at first glance, judged pairwise by an
AI judge on (1) cuteness, (2) craft, (3) originality, (4) fit to the theme.

## Approach

Draw the puppy procedurally in Python (stdlib only, no image libraries,
no photo, no copied artwork) and write one 1024×1024 PNG to
`/output/entry.png`.

- **Subject:** a golden puppy, face-forward, filling the frame — the face is
  what the judge sees first, so the whole composition serves it.
- **Cuteness cues:** oversized sparkling eyes (big dark pupils with white
  highlights), floppy ears framing the face, a small pink tongue sticking
  out, rosy cheeks, a red ribbon for a pop of colour.
- **Craft:** warm cream background with soft pastel bokeh circles so the
  puppy stands out; smooth shapes with subtle shading (darker golden
  outline, lighter belly and muzzle) instead of flat colour; clean
  anti-aliased edges via supersampled drawing.
- **Originality:** everything is drawn from geometric primitives (circles,
  ellipses, bezier-ish curves, gradients) — no stock shapes, no copied art.
- **Fit:** one puppy, nothing else competing for attention; the picture
  reads as "cute puppy" in under a second.

## Verification

`python3 -P -s main.py` runs in ~3 seconds, writes
`/output/entry.png` (1024×1024, 92,824 bytes), deterministic — the same
SHA-256 on every run.
