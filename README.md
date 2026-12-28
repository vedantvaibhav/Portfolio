# Portfolio

Vedant's portfolio: a caricature bust in a work jacket with a tape player clipped to the zip. Each tape is a category (Product, Motion, Code, Me). He turns as you scroll, and swaps the tape when the category changes.

## Run it

It is plain HTML, CSS and JavaScript, no build step. From this folder:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open http://localhost:8000.

## Change it

- **Words, projects, links:** `site/content.js`. A project's `cover` is either a drawn sample (0, 1, 2) or the path of a picture, such as `'site/work/mysa.jpg'`. Its page is at `#product/its-slug`. Set `sample: ''` when the samples are gone.
- **Colours, music, how far he turns:** the top of `site/site.js`. `CLIP` places the player on the jacket.
- **Look of the page:** `site/styles.css`.
- **His pictures:** `site/assets/`, with lighter copies for phones in `site/assets/small/`. Made by these, in order (the first two need the frames in `previews/walkman/assets/bust` and the front view `character-sheet/v11/takes/front_a.jpg`):

```bash
python3 tools/jacket_tag.py BUSTDIR TAKE.jpg tagged.png      # the sleeve tag
python3 tools/jacket_rig.py BUSTDIR tagged.png site/assets   # head, collar and the swaying jacket
python3 tools/clip_player.py OUTDIR FONTDIR COVER.png ANGLE  # the player, once per category
python3 tools/pack_jacket.py RENDERS site/assets             # the player's pictures on one sheet each
python3 tools/pack_site.py site/assets                       # the phone copies
```

Only his head really turns; the jacket is one front picture that sways up to 13 degrees.

## Earlier versions

Studies are in `previews/`. The first site, where he turns all the way round as you scroll, is `previews/turntable/`; the notes below are about that one. It needs `npm install` and `npm run build` after a change in `src/`.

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
- Next: frames from short video clips made from the character sheet, which stay much closer to it than the sculpt. The first test clip is in `character-sheet/v3/clips/`, and the steps are in `character-sheet/v3/VIDEO.md`.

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
