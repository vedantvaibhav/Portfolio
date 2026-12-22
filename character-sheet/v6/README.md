# Character sheet v6: lighter skin, moulded stickers, sleeve label

- `with_stickers.jpg`, `close_ups.jpg`, `skin_shade.jpg`: to look at.
- `plain/`: all eight views without stickers. `stickers/`: the three front-facing views with stickers and label. The profile and back views still need theirs.
- `blank_shirt/`: views without the shirt print. Skin from `tools/lighten_skin.py`, print from `tools/print_shirt.py`.

How a sticker gets stuck on: the art (`stickers/chosen/`) is laid flat on the plain view, an image pass (gemini-nano-banana-3, 2K, 0 credits)
bends it over the face, and `tools/blend_stickers.py` keeps only the sticker areas so face and skin stay exactly as approved.
Tiny text gets garbled in that pass, so the university emblem is put back from the real file:
`python3 tools/real_emblem.py IN.jpg stickers/chosen/christ.png OUT.jpg 969 1099.8 98.5 128 3`

Status: replaced by `../v7/`, which has the revised stickers on every view. `plain/` here is still the clean base.
