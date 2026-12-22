# Turning the sheet into the scroll sequence

The head on the page is a set of still frames that scrolling plays back and forth. The frames come from short video clips, and each clip is pinned to the approved sheet at both ends:

- the **start picture** is one view from the sheet;
- the **end picture** is the next view, 45 degrees round.

So the character returns to the approved design every 45 degrees and can't drift far.

## Steps

```bash
python3 tools/sheet_frames.py                     # lift each view out of the sheet -> frames/
# make one clip per pair of views (prompt and settings below)
python3 tools/even_turn.py clip.mp4 frames_out 12 # evenly spaced frames, so the pace is steady
python3 tools/build_seq.py bust frames_all        # cut out, crop, write assets/seq/bust
python3 tools/build_eyes.py bust                  # lift the irises out, so the eyes can move
```

For a set that covers only part of the turn, give it `"from"` and `"to"` angles in `manifest.json` (see `previews/video-turn/`).

`build_eyes.py` needs no extra clips: it cuts the eye openings out of each frame, paints a clean eye white behind them and saves each iris separately. The page then moves the irises, so he follows the cursor, or glances around when there isn't one.

`frames_all` is the folder with every clip's frames joined in order of angle.

The three back views overlap in the current sheet, so `sheet_frames.py` skips them. They need clean versions before the clips that use them can be made.

## Clip settings

Wan 3.0 on Sloosh: 3:4, 1080p, 2 seconds, no audio, prompt rewriting off. 2.97 credits each.

> Turntable of a stylised 3D cartoon bust sculpture on a plain flat warm light grey background. The whole bust, head and shirt together, rotates smoothly and steadily in place at constant speed, like an object on a slowly turning display stand, from facing the camera to a three-quarter view. The character stays frozen like a sculpture: the same nervous grimace with clenched teeth, same wide eyes, same raised worried eyebrows, same sculpted black hair, same small silver ear studs, same plain black t-shirt. The mouth does not move, no blinking, no talking. Locked camera, no zoom, no pan, no cuts. Constant soft studio lighting, no shadow on the background, background stays completely plain and unchanged.

Change "from facing the camera to a three-quarter view" to match the pair.

## Preview

`previews/video-turn/` is the page with the test clip only (serve the folder and open it).

## Clips

| Clip | From | To | Status |
|---|---|---|---|
| `clips/bust_000_045.mp4` | front | three-quarter | test, good |
