# B-roll Ads

A paid ad, not a social post. One continuous clip of the practitioner doing something ordinary (walking, making tea,
at her desk, with a client) plays silent under screens of white rounded boxes with black text. The words do the
selling; the clip only proves a real person is behind them. Built for Meta (Reels and Stories placements).

Script it, storyboard it, change it, render it: the same four steps as every format, all in `pipeline/adbroll.py`.

## The rules

**Frame and length**
- 1080x1920, 24 to 30 seconds, silent (Meta autoplays muted; music goes on in Ads Manager if wanted).
- ONE continuous clip. Two at most, with one hard cut. Never slow motion, freeze frames or reverse to stretch it:
  pick a longer take instead.
- The face lives in the top half. `focus_y` (0 = top of the source, 1 = bottom) moves the crop until it does.
- The text lives between y 700 and 1380: under the face, above Meta's caption and buttons. `check` measures it.

**Look**
- White rounded boxes, black text, nothing else. No brand colours, no gradients, no strikethrough, no emoji
  (the red x and green check marks are drawn).
- A heading and the list under it share one screen. A list that does not fit splits into two screens, each with
  the heading.
- Lab screenshots and proof photos go on the screen they prove, under its list, in their own white frame.

**Order of the screens** (5 to 7 of them)
1. **Hook.** A small callout naming the condition ("HASHIMOTO'S?"), one curiosity line, the practitioner's name and
   credentials. A proof photo can sit here.
2. **Symptoms.** "If you're dealing with" plus 3 to 5 red-x lines in the patient's own words.
3. **What they're told.** "And you've been told" plus the dismissals, in quotes.
4. **The missing link.** What functional testing often finds, as green-check lines, with the lab screenshot under it.
   Never name a lab company or test brand.
5. **Proof.** A client result, a text message screenshot, a before and after number.
6. **Bridge.** One line from "this is fixable" to "here is how to start".
7. **CTA.** Comment a word, or tap the button. The CTA may share the bridge screen.

**Words**
- Read time: about 3 words a second plus a beat. `check` flags a screen too short for its words.
- The practitioner's voice, plainly. No em dashes or en dashes (`check` flags them), no hype words, no medical
  promises ("cure", "guaranteed"). Say "often", "many of my clients", "can".

## The steps

1. **Intake.** Ask for: the clip (or two), the condition and niche, the offer and CTA word, credentials, and any proof
   (client texts, lab screenshots, results). If the creator has an ads playbook or talking points doc, read it.
2. **Start the ad.** `python3 KIT/pipeline/adbroll.py new <slug> <clip> [<clip2>]` makes `HOME/ads/<slug>/ad.json`
   from a starter and copies the clip into `assets/`. Put proof images in `assets/` too.
3. **Write the screens** into `ad.json` following the order above, and set `focus_y` by looking at a frame.
   Write 2 or 3 versions when asked for variations (`<slug>-a`, `<slug>-b`): change the hook and the proof, keep
   the middle.
4. **Check.** `adbroll.py check <slug>` until it prints `CHECK OK`.
5. **Storyboard.** `adbroll.py board <slug>` writes `board/board.html`: every screen as a still over the real clip,
   the rule check, and a note box per screen. Open it, tell the creator to leave notes and press "Copy notes for
   Claude", then stop and wait.
6. **Change.** Apply the notes to `ad.json` (words, timing via `until`, clip start, `focus_y`), check, board again.
   Timing is the edit here: a screen's `until` is its cut point; the clip's `start` picks which seconds play.
7. **Render** after "go": `adbroll.py render <slug>` writes `out/<slug>.mp4`. Watch the first and last second and
   one middle screen before handing it over.

## ad.json blocks
`callout`, `heading`, `text`, `list` (`mark`: x, check, dot, none), `checklist` (title plus green checks in one
box), `image` (`src`, `height`), `cta`. The full format is at the top of `pipeline/adbroll.py`.
