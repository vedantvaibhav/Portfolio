# Portfolio

A portfolio in the spirit of a claymation-style "About me" page: a big stylized bust of Vedant whose eyes follow the cursor, and a scroll-driven camera that visits stickers on his face while the résumé scrolls by.

## Run it

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open http://localhost:8000 (run it from this folder).

## How it works

- **The bust** is one front-view render cut into layers (`assets/bust/`): `body.webp`, `head.webp` (split at the jaw so the head can tilt on its own), and per eye an iris sprite, a socket mask and a lid-shadow overlay. The eyes follow the pointer; the bust tilts gently toward it.
- **The camera** (`main.js`) is driven by scroll. Each section has a `data-shot`; the shots (zoom, which point of the face, where it lands on screen) live in `tools/bust.json` and end up in `assets/bust/layout.js`.
- **Sections:** hero → résumé (one sticker per entry, zoomed in) → works (dark panel slides in) → side projects → contact. All copy is placeholder.
- **Stickers:** dashed "sticker N" slots mark where the sticker art will go (`slots` in `tools/bust.json`, as fractions of the bust image).

## Rebuilding the bust

`tools/build_bust.py <render.jpg> <cutout.png> tools/bust.json assets/bust/` smooths the skin, paints in the eye whites, cuts out the irises, makes the earrings shinier and splits head/body. The render and its background-removed cut-out are not stored in the repo.

Earlier explorations: `character-sheet/` (2D sheets), `3d/` (the Sloosh 3D attempt, set aside) and `previews/` (screen recordings).
