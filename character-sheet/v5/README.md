# Character sheet v5: some shine back, rosier skin, smaller print

- `turnaround.jpg`: the sheet. `frames/`: the eight aligned views, 1350x1800, for the video clips. `views/`: the same at full size.
- `blank_shirt/`: every view without the graphic. The graphic is put on by code, so it is clean and the same from every angle:
  `python3 tools/print_shirt.py character-sheet/v5/blank_shirt character-sheet/v5/shirt_print.png character-sheet/v5/views --size 0.85`
  then `python3 tools/make_sheet.py character-sheet/v5/views character-sheet/v5/turnaround.jpg`.
- Front: v4 plus a satin sheen. Other views: v4 poses with the new front as reference. Shirt texture is v4's.
- Colour: `tools/soft_grade.py --amount 0.15 --pink 0.35`, then every view's skin matched to the front.

Status: waiting for approval. No clips have been made from it yet.
