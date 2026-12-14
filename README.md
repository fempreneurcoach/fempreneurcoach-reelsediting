# Fempreneur Reels

Your footage in, a finished vertical reel out, in your own style. A storyboard you comment on comes first;
nothing renders until you say go.

## Install (Claude Code)

```
/plugin marketplace add fempreneurcoach/fempreneurcoach-reelsediting
/plugin install fempreneur-reels@fempreneur-reels
```

## Use

| Command | What it does |
|---|---|
| `/fempreneur-reels:setup` | Sets everything up on your computer, once (10 to 20 minutes the first time) |
| `/fempreneur-reels:style` | Builds your style from your brand and 2 or 3 videos you like, or changes it later |
| `/fempreneur-reels:reels` | Edits a video. Asks the format, or name it: `/fempreneur-reels:reels lofi take.mov` |

Every video goes: your style, then a storyboard you comment on, then the cut editor where you preview and
change the cut yourself, then the render. Nothing renders until you say go.

## Formats

- **Hi-fi**: produced. Two framings of one take, full-screen data cards, type behind your head.
- **Lo-fi**: phone selfie. You never leave the frame; real screenshots land on top of you or behind your head.
- **Showcase**: the show-off edit. A different hand-built effect on every beat, one recurring motif, dense sound.
- **B-roll reel (social)**: nobody talking to camera. Text over your clips, a montage, or your voiceover with captions, in your style.
- **Carousel**: slide posts for Instagram and LinkedIn in your style, from cover to CTA, with a storyboard to comment on. PNGs plus a PDF.
- **B-roll Ad (paid)**: a Meta ad with its own rules. One silent clip, white boxes with black text, hook to CTA.
- **Pull Reels**: hand it a long video (a Live, podcast or webinar) and get the best moments back as reels.

## Styles by name

Nine social styles can be asked for by name (Symptom Checklist, Numbered Desk Yap, Day-in-the-Life Voiceover and
more): `skills/reels/modes/STYLES.md` lists them, and the guide draws each one.

## The guide

`guide/` is a tabbed page for creators: setup, commands, every step from style board to render, the styles drawn
as phone mock-ups, the effects library, the HyperFrames catalog and B-roll Ads. Rebuild it with
`python3 guide/build.py` after changing the kit.

## Your style on every page

The style you build first with `/fempreneur-reels:style` (your colours, fonts and style guide) is what every
page wears: the storyboard, the cut editor and the effects picker, as well as the videos themselves.

## Effects picker

Say "what effects are there?" (or `/fempreneur-reels:reels effects`) and a page opens, in your own style, with every effect: the
hand-built effects, the data cards and the HyperFrames catalog, with previews. Tap the ones you want, press
**Copy request**, and paste it back with your clip.

Everything you make, and your style, lives in `~/fempreneur-reels/`. Updates never touch it.

## License

Copyright (c) 2026 thefempreneurcoach. All rights reserved: see `LICENSE`. Third-party components and their
licenses: `THIRD-PARTY-NOTICES.md`.
