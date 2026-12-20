# Portfolio

A portfolio site in the spirit of a claymation "About me" page. v1 is just the hero: a flat clay head of Vedant, cut from the approved character sheet.

## Run it

Any static server works, for example:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000. Add `?smooth` to the URL to turn off the stop-motion jitter.

## How the head works

- `assets/bust/head.webp` and `body.webp` are the cut-out bust, split at the jaw so the head can move on its own.
- The eye whites are painted in; `iris-*.png` sit in masked sockets (`eye-*-mask.png`) under a lid shadow (`eye-*-shade.png`) and follow the cursor.
- `main.js` tilts the whole bust in 3D toward the pointer and redraws at 12 fps with a tiny random offset, for a stop-motion feel.
- `tools/` holds the Python scripts that made the layers from the full-size character sheet. They expect the source images on disk; they are kept for reference.

Earlier explorations: `character-sheet/` (2D sheets) and `3d/` (the Sloosh 3D attempt, set aside).
