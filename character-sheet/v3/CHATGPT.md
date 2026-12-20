# Making the image sequence in ChatGPT

The page will play these frames as you scroll, like Apple's product pages. Scrolling turns the head toward each sticker in the résumé, then round to the back of the head for Works.

## What to upload to ChatGPT

All of these are in this folder:

- `turnaround.jpg`: the 8-angle sheet, the main reference
- `closeups.jpg`: big faces, for detail
- `views/00_front.jpg`: the starting pose

## Option A (recommended): two turntable videos with Sora

Separate stills never line up perfectly from frame to frame, so an orbit made from them flickers. One continuous video stays consistent, and I cut it into frames. Make both videos in a new chat, with the three files above attached.

### Video 1: full bust, 360°

> Using the attached character sheet as the exact design reference, make a smooth 360-degree turntable video of this stylized 3D clay character, a bust from mid-chest up.
>
> Keep all of these from the sheet: the same face, the nervous grimace with clenched teeth, the big brown eyes, the swept-up black hair in soft chunky clumps, the small silver stud earrings and the loose black crew-neck t-shirt.
>
> The camera is locked, perfectly still, at eye level, with the character centred and filling about 70% of the frame height. The character rotates on the spot at a constant slow speed, one full turn clockwise as seen from above: front, then his left side, then the back, then his right side, and back to the front.
>
> The expression stays frozen the whole time. No blinking, no talking, no hair or clothing movement, no camera shake, no zoom, no cuts.
>
> Use soft, even studio lighting with gentle shadows, a matte soft-vinyl look, smooth skin with no wrinkles, on a plain flat light warm-grey background (#dcdad3). No floor, no text.
>
> 10 seconds, 1:1, highest resolution.

### Video 2: head close-up, 360°

Use the same prompt, with two changes:

- Replace "bust from mid-chest up" with "head and neck close-up".
- Replace "filling about 70% of the frame height" with "the head filling about 85% of the frame height".

This one gives sharp frames for the zoomed-in résumé stops.

### If a video drifts

- Ask for a regenerate.
- Or add: "The face must match the reference exactly in every frame. Rotate the character, do not change it."
- If the full turn keeps failing, a 180° version (front → his left profile → back) is enough. I can mirror it for the other side.

## Option B: stills, if video isn't available

Ask for one image per angle, with the same three files attached each time:

> Using the attached character sheet as the exact design reference, render this same stylized 3D clay character, bust from mid-chest up, turned **{ANGLE}** degrees to his left from the front view (0 = facing camera, 90 = his left profile, 180 = back of head).
>
> Same face, same nervous grimace with clenched teeth, same hair, earrings and loose black t-shirt. Same camera distance, height and framing as the attached `00_front.jpg`, character centred. Soft even studio light, matte soft-vinyl look, smooth skin.
>
> Plain flat light warm-grey background (#dcdad3). Square image.

Run it for ANGLE = 0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165 and 180. That's 13 images. I'll mirror them for the other side, and blend between them so the turn looks smooth.

## Sending them back to me

Save the videos or images into `character-sheet/v3/chatgpt/` in the project on your Mac, then push:

```bash
cd ~/Portfolio
mkdir -p character-sheet/v3/chatgpt
# move your downloads in, e.g.:
mv ~/Downloads/*.mp4 character-sheet/v3/chatgpt/
git add character-sheet/v3/chatgpt
git commit -m "ChatGPT sequence source"
git push
```

Then tell me it's pushed. I'll then:

- cut the frames;
- remove the background;
- match brightness across frames;
- build the scroll player with the stickers and cursor eyes on top.

If `git push` asks for a login and fails, use the GitHub website instead:

1. Open the repo and switch to the `claude/sleepy-gates-14cg39` branch.
2. Go into `character-sheet/v3/`.
3. Choose **Add file → Upload files**, drop the files in, and commit.
