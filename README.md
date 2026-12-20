# Portfolio

An "About me" page built around a caricature bust of Vedant. As you scroll, he turns: a full bust in the hero, close-ups of the face while the résumé scrolls by, then the back of his head for Works.

The page now plays an **image sequence**: pre-rendered turntable frames of the character, scrubbed by scroll (`src/seq.js`). The earlier real-time 3D head is still there at `?3d` (see "The 3D head" below).

## Run it

```bash
npm install
npm run build
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open http://localhost:8000 (run it from this folder). `npm run watch` rebuilds `assets/seq.js` and `assets/app.js` as you edit `src/`.

## The image sequence

- **Frames** live in `assets/seq/<set>/NNN.webp`, cut out onto transparency. `bust` is the full bust turning 360°. An optional `close` set (a head close-up turntable) is used for the résumé shots and cross-fades with the bust; without it the bust is simply shown bigger.
- **`assets/seq/manifest.json`** describes each set (frame count, size, and where the head sits in the frame, so two sets line up) and holds the **shots**. Each section's `data-shot` names one: `set`, `angle` (degrees he has turned), `headH` (head height as a share of the screen), `x`/`y` (where the head sits), plus `works`/`fade` and `mobile` overrides. The player eases between shots as their sections pass the middle of the screen.
- With dense frames (36 or more) the cursor turns his head a little (`cursorDeg`). With few frames, neighbours cross-fade.
- The current frames are **sculpted and rendered in Blender** (36 frames per turn, every 10°), in two steps:

  1. `tools/sculpt_head.py` takes the soft clay head (`assets/head/src/soft.glb.gz`) and sculpts it toward the character sheet. It wipes the generated eyes, eye bags, brows and mouth back to clean skin, then builds new ones: wide-open lids fitted over bigger eyeballs, chunky embossed brows, and a carved grimace filled with two rows of separate teeth (and gums). It also lengthens and loosens the T-shirt. Every measurement (eye position and size, brow curve, mouth shape, tooth widths, shirt length) is in `assets/head/sculpt.json`.
  2. `tools/blender_render.py` lights the result (warm key, cool rim, soft sky, a catchlight for the eyes) and renders it on transparency with Cycles. The eyes follow the camera up to 20°.

```bash
pip install bpy==5.3.1
python3 tools/sculpt_head.py assets/head/src/soft.glb.gz head.blend
python3 tools/blender_render.py head.blend renders --stills      # test stills (add --only front_close,bust_front)
python3 tools/blender_render.py head.blend renders --turn 36 --shot bust --size 1100 --samples 24
python3 tools/blender_render.py head.blend renders --turn 36 --shot close --size 1000 --samples 24
python3 tools/build_seq.py bust renders/bust --frames 36 --size 1200
python3 tools/build_seq.py close renders/close --frames 36 --size 1200 --fade-bottom 0.18
```

  The close-up is shot from the bust's distance with a longer lens, so the two sets line up exactly when they cross-fade. On a 4-core machine each turntable takes about 10 minutes. `previews/sculpt-vs-sheet.jpg` compares the result with the sheet.
- Sora turntable videos can replace them instead (prompts in `character-sheet/v3/CHATGPT.md`):

```bash
python3 tools/build_seq.py bust character-sheet/v3/chatgpt/bust.mp4 --frames 72
python3 tools/build_seq.py close character-sheet/v3/chatgpt/close.mp4 --frames 72 --fade-bottom 0.18
```

`build_seq.py` takes a video or a folder of images, picks evenly spaced frames, removes the background (rembg, `isnet-general-use`), crops every frame with one box so the turn doesn't jump, finds the head, and updates the manifest (the shots are kept). Frames that already have transparency (Blender renders) skip the background removal. Use `--turn 180` for a half turn (the other half is mirrored). Needs `rembg scipy pillow numpy` and ffmpeg.

## The 3D head (`?3d`)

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
