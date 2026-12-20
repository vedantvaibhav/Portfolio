# Portfolio

An "About me" page built around a 3D caricature bust of Vedant. The eyes follow the cursor and make eye contact when it rests in the middle. As you scroll, the camera orbits the head: it visits stickers stamped on the face while the résumé scrolls by, then swings round to the back of the head for Works.

## Run it

```bash
npm install
npm run build
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open http://localhost:8000 (run it from this folder). `npm run watch` rebuilds `assets/app.js` as you edit `src/`.

## How it works

- **The head** (`assets/head/head.glb`, about 2.7 MB, 27k triangles) was generated from a four-view turnaround of the approved character with Hunyuan 3D. It was then remeshed for the web with Tripo.
- **The scene** (`src/app.js`, three.js) loads the model, lights it, and adds:
  - **Eyeballs** (`src/eye.js`). Each one is a sphere with an iris painted at its front, turned with `lookAt` toward the viewer and offset by the cursor.
  - **A row of teeth** behind the mouth, so the generator's gaps read as clenched teeth.
  - **Stickers.** These are decals projected onto the skin (`src/sticker.js` draws placeholder art).
- **The camera** follows the scroll. Each section has a `data-shot`. The shots live in `assets/head/scene.json`:
  - the orbit angle (yaw/pitch) and distance;
  - what it looks at, either a point or a sticker;
  - where the subject sits on screen.

  The camera eases between the shots as their sections pass the middle of the screen.
- **Sections:** hero → résumé (one sticker per entry) → works (dark panel, back of the head) → side projects → contact. All copy and sticker art are placeholders.
- `assets/head/poster.webp` is shown while the 3D loads.

## Rebuilding the head

`python3 tools/prep_head.py tools/head_src.glb assets/head/head.glb` takes the remeshed model and:

- finds the painted eyes, fits an eyeball sphere to each, sinks the painted eye surface behind it and darkens it into a socket;
- patches tooth gaps in the texture;
- prints the eye spheres and the teeth arc to paste into `scene.json`.

Needs `numpy pygltflib pillow opencv-python`.

## Debugging

- Add `?debug` to the URL to expose `scene`, `camera`, `eyes`, `stickers` and `cfg` on `window`.
- `?capture` stops the render loop so a script can step `frame(t)` frame by frame. That is how `previews/3d-head-demo.mp4` was recorded.

Earlier explorations: `character-sheet/` (2D sheets), `3d/` (the first Sloosh 3D attempt) and `previews/` (screen recordings).
