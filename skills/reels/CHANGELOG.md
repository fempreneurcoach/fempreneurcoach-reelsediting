# Changelog

## 0.1.0
- First release of Fempreneur Reels, built on Reel Kit 1.0.0 (its history: `UPSTREAM-CHANGELOG.md`).
- One command, `/fempreneur-reels:reels`, asks the format: hi-fi, lo-fi or showcase.
- Pull Reels: finds the best standalone moments in a long video (Live, podcast, webinar), ranks them and turns each pick into a reel (`pipeline/pull.py`, `modes/PULL.md`).
- Its own home folder, `~/fempreneur-reels` (`$FEMPRENEUR_REELS_HOME`), so it runs side by side with Reel Kit.
- Cut editor (`pipeline/cutedit.py`, `storyboard/cutedit.html`): after the storyboard, preview the cut framed 9:16 and change it yourself: cut or restore words, nudge, reorder or remove clips, undo, notes, save.
- Effects picker (`effects/build.py` writes `~/fempreneur-reels/effects/index.html` in the creator's own style): every effect, data card and HyperFrames catalog item with previews; tap to pick, copy a ready request.
