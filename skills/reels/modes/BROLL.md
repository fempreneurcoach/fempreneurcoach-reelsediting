# B-roll reels (social)

Reels with no one talking to camera: lifestyle or routine clips under on-screen text, a song added in Instagram, or
the creator's own voiceover with captions. Same engine as B-roll Ads (`pipeline/adbroll.py`), in the creator's own
look: `"look": "social"` uses their pack's fonts, white text with a soft shadow, a box only where a block asks for one
(`"box": true`).

Three shapes (see `modes/STYLES.md` for when each fits):
- **Text over one clip** (Symptom Checklist): one 6 to 12 second clip, a boxed title, a list. Made to loop and be
  paused. No audio: the creator adds a trending sound in Instagram.
- **Text montage** (Aesthetic Text Montage): 4 to 8 clips of 1 to 2 seconds each, one short line of text. No audio,
  or `"music"` if they hand over a track they have the rights to.
- **Voiceover** (Day-in-the-Life Voiceover): 6 to 15 clips in the order of the day, the creator's voice note as
  `"voice"`, `"captions": true` for word-by-word captions, a title screen for the hook, optional `"music"` under it at
  low volume. The length is the voice note's length.

Steps:
1. `python3 KIT/pipeline/adbroll.py new <slug> <clip> [<clip> ...] --social`, then put the voice note or track in
   `assets/` and name it in ad.json.
2. Every clip but the last gets `"length"` (seconds it plays) and `"start"` (where in the file); look at the clips'
   frames and pick the best seconds. Cut on movement, never mid-gesture; keep the order of a real day.
3. Write the screens (hook first, readable in 1.5 seconds), `check`, `board`, wait for notes, change, `render`.

## From photos
Every shape above also works from still photos (jpg, png, webp): hand them to `adbroll.py new <slug> photos... --social`
in order. Each photo holds 2.5s by default (set its `length`), the reel's length is the sum, and `focus_y` / `zoom`
frame it like a clip. Photo-slideshow styles in `modes/STYLES.md` (editorial serif, magazine cover, bold and script
story slides, notes-app list, cut-out collage) are made this way. The same photos can also become a carousel
(`modes/CAROUSEL.md`): offer both when the creator hands over a set of photos.
