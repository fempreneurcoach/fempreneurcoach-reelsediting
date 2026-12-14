# Changelog

## 1.0.1
- Copyright holder is thefempreneurcoach.

## 1.0.0
- Design comes first: no reel is edited until the style board is approved. The board now has a notes box per section, an approve tick and "Copy notes for Claude".
- After approval, the first reel is designed (format, then a named style) before the clip comes in.
- B-roll ad order: hook with callout and before/after, credentials, symptoms, two bridges, client wins, CTA. Checks enforce it.
- On-screen hook rule (HOOKS.md) and Instagram safe zones (SAFE.md) for every format.
- Fempreneur Reels is copyright thefempreneurcoach, all rights reserved (LICENSE).

## 0.1.0
- First release of Fempreneur Reels.
- One command, `/fempreneur-reels:reels`, asks the format: hi-fi, lo-fi or showcase.
- Pull Reels: finds the best standalone moments in a long video (Live, podcast, webinar), ranks them and turns each pick into a reel (`pipeline/pull.py`, `modes/PULL.md`).
- Its own home folder, `~/fempreneur-reels` (`$FEMPRENEUR_REELS_HOME`).
- Cut editor (`pipeline/cutedit.py`, `storyboard/cutedit.html`): after the storyboard, preview the cut framed 9:16 and change it yourself: cut or restore words, nudge, reorder or remove clips, undo, notes, save.
- Effects picker (`effects/build.py` writes `~/fempreneur-reels/effects/index.html` in the creator's own style): every effect, data card and HyperFrames catalog item with previews; tap to pick, copy a ready request.
