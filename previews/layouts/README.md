# Project layouts

Projects on one side, him and his tape player on the other. Scrolling into a category changes the tape and turns his head; picking a tape scrolls to it.

- `#hand`: he holds the player, projects as cards. `#pocket`: player in his shirt pocket, he is on the left, projects in a sideways row. `#ledge`: player on a counter, projects as an index that opens.
- `layouts.js`: `CATS` (names, colours, sample projects) at the top; `measure()` places everything per layout. `covers.js`: sample covers.
- `assets` points to `../walkman/assets`. The hand and pocket come from `tools/hand.py` and `tools/pocket.py`, then `tools/pack_walkman.py ... hold HAND POCKET`.
- Look at it with `python3 -m http.server` in this folder.
