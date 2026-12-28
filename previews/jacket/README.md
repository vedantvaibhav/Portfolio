# Jacket prototype

He wears the open jacket with a small tape player clipped to the zip. Drag his head, click the player, pick a tape, use the arrow keys, or scroll the projects.

- Prototype trick: the jacket is one front picture (`character-sheet/v11`, take A) that sways up to 13 degrees; only the head is the real turning video. No jacket views from the side yet.
- `jacket.js`: `CATS` at the top (names, colours, sample projects), `CLIP` places the player, `measure()` lays out the page. `covers.js` is shared with `../layouts`.
- `assets/`: `tools/jacket_rig.py` (head, body, collar), `tools/clip_player.py` then `tools/pack_jacket.py` (player). The rest links to `../walkman/assets`.
- Look at it with `python3 -m http.server` in this folder.
