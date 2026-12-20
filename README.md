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

- **The head** (`assets/head/head.glb`, about 390 KB, 100k triangles) was generated from a four-view turnaround of the approved character with Hunyuan 3D. `tools/build_head.py` then softened it into simple clay shapes:
  - the colour moved from the detailed texture onto the surface and was blurred;
  - the wrinkles, eye bags and hair grooves were smoothed away;
  - it was compressed with meshopt.
- **The scene** (`src/app.js`, three.js) lights the head with a warm key light (with soft self-shadow), a cool fill and a hemisphere light. It adds:
  - **Eyeballs** (`src/eye.js`). Each one is a sphere with an iris painted at its front, turned with `lookAt` toward the viewer and offset by the cursor.
  - **Wind.** A small vertex-shader sway on the hair and shirt.
  - **Stickers.** These are decals projected onto the skin (`src/sticker.js` draws placeholder art).
- **The camera** follows the scroll. Each section has a `data-shot`. The shots live in `assets/head/scene.json`:
  - the orbit angle (yaw/pitch) and distance;
  - what it looks at, either a point or a sticker;
  - where the subject sits on screen.

  The camera eases between the shots as their sections pass the middle of the screen.
- **Sections:** hero → résumé (one sticker per entry) → works (dark panel, back of the head) → side projects → contact. All copy and sticker art are placeholders.
- `assets/head/poster.webp` is shown while the 3D loads.

## Rebuilding the head

```bash
tools/build_head.sh raw.glb
```

`raw.glb` is the generator's output, which is not stored in the repo. The script:

- runs `tools/build_head.py`, which welds, softens, fits the eyeballs and paints the eye openings white;
- simplifies the result with gltf-transform (`RATIO`, default 0.2);
- compresses it with meshopt into `assets/head/head.glb`.

`build_head.py` prints the eye spheres and colours to paste into `scene.json`. Its optional arguments set how much the skin, hair and shirt melt (defaults 120, 200, 300).

Needs `numpy scipy trimesh pygltflib pillow` and Node (for `npx @gltf-transform/cli`).

## Debugging

- Add `?debug` to the URL to expose `scene`, `camera`, `eyes`, `stickers` and `cfg` on `window`.
- `?capture` stops the render loop so a script can step `frame(t)` frame by frame. That is how `previews/3d-head-demo.mp4` was recorded.

Earlier explorations: `character-sheet/` (2D sheets), `3d/` (the first Sloosh 3D attempt) and `previews/` (screen recordings).
