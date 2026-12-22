# Clips from sheet v10

| Clip | From | To | Status |
|---|---|---|---|
| `clips/turn_000_-45.mp4` | front | right three-quarter (07) | good, dog's face repaired |
| `clips/turn_-45_-90_raw.mp4` | 07 | right side (06) | good as it came |
| `clips/turn_000_045_raw.mp4` | front | left three-quarter (01) | good up to frame 32, then he overshoots and comes back: trimmed there. Emblem and sleeve tag repaired |
| `clips/turn_045_090_raw.mp4` | 01 | left side (02) | good, emblem and tag repaired |
| `clips/turn_090_135_raw_rejected.mp4` | 02 | left back (03) | rejected: turned the wrong way, then jumped. Frames 38-59 do show a clean turn from the back (04) to 03 |
| `clips/sweep_-90_090.mp4` | | | the first four, repaired, evened out and joined |

`_raw` is the clip as generated. Settings: Wan 3.0, 3:4, 1080p, 2 seconds, no audio, no prompt rewriting, start and end picture from
`tools/make_sheet.py` (it writes aligned pictures to `frames/`, not kept here). 2.971 credits.

Repairs: the first clip held everything steady except the dog's face, which it redrew. `tools/track_dog.py` and `tools/lay_dog.py` put the real art back.
Check small faces and lettering in every new clip: dog, Christ text, sleeve label. The diamond comes out a little squarer than the sheet's.

Emblem and tag: `tools/hold_art.py` follows the skin or cloth back from the end that matches the sheet and lays the sheet's own
pixels there. `tools/turn_tag.py` turns the sleeve tag into view in the front-to-left clip, where it popped in at the front.

Steps after the clip:

```bash
python3 tools/even_turn.py clip.mp4 even 24
python3 tools/cut_flat.py even cut            # flat backdrop: no model, no nicks in the ears
python3 tools/build_seq.py bust cut --size 1500
python3 tools/build_eyes.py bust
```

Joined set: 79 frames, -90 to 90, front at 39 (`build_seq.py --frames 90 --front 39`). The front-to-left clip is brought to the next clip's tone first.

Angles count turns to his left as plus, so this side runs from -45 to 0: reverse the frames before `build_seq.py`.
