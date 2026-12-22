# Character sheet v4: soft fabric look, printed t-shirt

Same face and expression as v3. What changed: hair is brushed fibre instead of moulded clay,
skin is matte, the shirt is washed cotton with the pixel-art print (`shirt_print.png`).

- `turnaround.jpg`: the sheet. `views/`: the eight pictures. `frames/`: the same, aligned, 1350x1800, for the video clips.
- Made with gemini-nano-banana-3, 3:4, 2K (0 credits): front from v3 with a material reference, then each angle from
  its v3 pose plus the new front, then a second pass on hair and skin.
- `tools/soft_grade.py IN OUT --amount 0.8` was run on every view; `tools/make_sheet.py character-sheet/v4/views character-sheet/v4/turnaround.jpg` builds the sheet and frames.

Status: waiting for approval. No clips have been made from it yet.
