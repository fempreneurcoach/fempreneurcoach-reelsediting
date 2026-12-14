# Where things go in the Instagram frame (safe zones)

Instagram lays its own buttons, caption and username over a reel, and crops it on the profile grid. Anything that
must be read (the hook, captions, text boxes, lists, screenshots, the CTA) stays inside these zones. Footage and
backgrounds can fill the whole frame.

## Reels (1080 x 1920, 9:16)

| Edge | Keep clear | Why |
|---|---|---|
| Top | 0 to y 220 | the "Reels" header, camera icon and status bar |
| Bottom | y 1470 to 1920 | username, caption, audio line, and the "Send message" bar |
| Right | x 980 to 1080, from y 1155 down | the like, comment, share, save and audio buttons |
| Left | x 0 to 35 | the phone's rounded edge |

So: **text lives between y 220 and y 1470, x 35 to 1045, and narrows to x 980 below y 1155.**

- **The hook** sits in the top half, between y 260 and y 900, so it reads before the eye drops to the caption.
- **Captions** sit between y 1100 and y 1400, centred, never lower.
- **Faces** stay in the top half of the frame, under the hook or with the hook behind the head.
- **Three photos above the head:** the strip sits between y 230 and about y 700, the hook right under it or on it,
  and the face below.

## The profile grid (the cover)

The profile grid shows the reel cropped to 3:4, **1080 x 1440, the middle of the frame (y 240 to y 1680)**. The
hook on the cover frame, and the face, must sit inside it so the grid looks clean. A cover made for 4:5 (y 285 to
y 1635) is safe in both.

## Paid ads (B-roll Ads, Meta)

Meta adds a bigger caption and a CTA button, so ad text stays between **y 700 and y 1380**, face above it.
`adbroll.py check` measures this.

## Carousels (1080 x 1350, 4:5)

Nothing is laid over the slide except the dots under it, but keep 60 px clear on every edge and nothing important
in the bottom 80 px. A 1:1 or 9:16 carousel follows the same 60 px margins.

## Stories (1080 x 1920)

Keep clear the top 250 (progress bar, name) and the bottom 340 (reply bar).

## Check it

Storyboards and boards show the safe zones: switch them on (`build.py --safe` for reels) before sending a
storyboard, and look at every frame that has text near an edge.
