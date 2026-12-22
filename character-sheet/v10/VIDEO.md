# Clips from sheet v10

| Clip | From | To | Status |
|---|---|---|---|
| `clips/turn_000_-45.mp4` | front | right three-quarter (07) | test, waiting for approval |

`_raw` is the clip as generated. Settings: Wan 3.0, 3:4, 1080p, 2 seconds, no audio, no prompt rewriting, start and end picture from
`tools/make_sheet.py` (it writes aligned pictures to `frames/`, not kept here). 2.971 credits.

The clip held everything steady except the dog's face, which it redrew. `tools/track_dog.py` and `tools/lay_dog.py` put the real art back.
Check small faces and lettering in every new clip: dog, Christ text, sleeve label. The diamond comes out a little squarer than the sheet's.

Steps after the clip:

```bash
python3 tools/even_turn.py clip.mp4 even 24
python3 tools/cut_flat.py even cut            # flat backdrop: no model, no nicks in the ears
python3 tools/build_seq.py bust cut --size 1500
python3 tools/build_eyes.py bust
```

Angles count turns to his left as plus, so this side runs from -45 to 0: reverse the frames before `build_seq.py`.
