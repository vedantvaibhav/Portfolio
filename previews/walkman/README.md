# Music portfolio mock-ups

He sits on the right in headphones; each category is a tape or a record. Changing it turns his head to one side, alternating sides.

- `#poster`: giant category word, tapes spread out below it. `#desk`: large player on a table, track card. `#record`: turntable and a crate of sleeves; drag the record to turn his head.
- `player.js`: `CATS` (names, colours, tempo) and `TRACKS` (sample projects) are at the top; `measure()` places everything per version.
- `assets/` is built, not edited: `tools/headphones.py`, `tools/walkman.py`, `tools/turntable.py`, `tools/sleeves.cjs` (covers in `tools/sleeves.html`), then `tools/pack_walkman.py`.
- Look at it with `python3 -m http.server` in this folder.
