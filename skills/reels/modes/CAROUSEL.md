# Carousels

Where text sits so Instagram does not cover or crop it: `modes/SAFE.md`.

The on-screen hook follows `modes/HOOKS.md`: curiosity (sometimes with a promise), a clue to the topic so the right viewer feels called out, and 4 to 12 words.

A post of slides (Instagram, LinkedIn) in the creator's own style pack: their fonts, their colours, their handle. No
video, no timeline. The same loop as every video: plan, storyboard with notes, then the finished files.

Tool: `PY KIT/pipeline/carousel.py` (`new`, `check`, `board`, `render`). Everything lives in `HOME/carousels/<slug>/`:
`carousel.json` (the whole carousel), `assets/` (their photos), `board/board.html` (the storyboard), `out/` (the
finished `01.png`... and `<slug>.pdf` for LinkedIn).

## Steps
1. **Ask only what you can't infer**: the topic or the source (a reel script, a blog post, a voice note, a caption),
   the style if they named one (`modes/STYLES.md`, Carousel rows), photos if the style uses them, and the CTA word.
   Size: 4:5 unless they say square (1:1) or story (9:16).
2. `carousel.py new <slug> [photos...] [--size 4:5]` copies the photos into `assets/` and writes a starter.
3. **Write the slides** into `carousel.json`. One idea per slide. Slide 1 is the cover and must stop the scroll on its
   own (cover, photos3, photo, stat or quote layout). The last slide is the CTA (save, share, comment a word). 6 to 10
   slides is the usual range; 20 is Instagram's limit. Under 60 words a slide; most slides far fewer.
   Pick layouts from the style's recipe: `cover`, `photos3` (three photos across the top, the viral grid), `text`,
   `list` (number, check, x or dot marks), `stat`, `quote`, `photo` (full bleed with a caption box), `split` (photo
   over words), `notes` (a phone notes page), `cta`. Grounds: light, dark, accent, photo.
4. `carousel.py check <slug>`: fix every PROBLEM before the storyboard.
5. `carousel.py board <slug>` and open `board/board.html` in their browser. Every slide as it will post, the words
   under it, a note box per slide and "Copy notes for Claude". Stop here until they answer.
6. Apply the notes (words, order, layouts, photos), `check`, `board` again. Repeat until they say go.
7. `carousel.py render <slug>`: hand over `out/` (the PNGs in order to post) and the PDF. Offer a caption for the post
   with the CTA word, in their voice.

## Writing rules
- Their words and voice; no em dashes, no hype, no medical promises.
- The cover promises one thing, the slides deliver it in order, the CTA asks for one action.
- Health topics: say "often", "can", "many of my clients"; never name a lab company or diagnose.
- A style named by the creator (or from the guide) sets the layouts, grounds and text treatment; their style pack
  always sets the fonts and colours.
