# B-roll Ads

Where text sits so Instagram does not cover or crop it: `modes/SAFE.md`.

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
- Before and after images go on the hook screen; client-win screenshots go on the screen before the CTA; lab
  screenshots go under the green checks.
- Lab screenshots and proof photos go on the screen they prove, under its list, in their own white frame.

**Order of the screens** (6 to 8 of them, 26 to 30 seconds)
1. **Hook, 0 to 3 seconds.** Always the callout naming who it is for ("HASHIMOTO'S?", "BLOATED BY 3PM?") plus one
   hook line written to `HOOKS.md` (curiosity, a clue to the topic, short). If there is a before and after (a photo, a lab number, a symptom score), it goes HERE, in the first
   3 seconds, as an image block under the hook line. No before and after: the callout and hook line alone.
2. **Who is talking, by second 6.** The practitioner's name and credentials ("Dr. Ana Ruiz, DNP, FNP-C") plus ONE
   trust and authority line: how many people helped, years in practice, or where she trained. For example:
   "I've helped 400+ women with Hashimoto's get their energy back" or "12 years in functional medicine, 3 of
   them reading labs other providers called normal." Never invented: use only what the practitioner gave you.
3. **Immediate association.** The viewer sees herself in it right away. Either the symptoms ("If you're dealing
   with" plus 3 to 5 red-x lines in the patient's own words) or what she is being told to do right now ("You've
   been told to" plus red-x lines: "eat less and move more", "take the pill and wait", "it's just stress").
   Pick the one that fits the hook; use both only if the ad is 30 seconds.
4. **Bridge 1: what she's doing isn't working.** Why the advice she's following keeps failing her, in one heading
   and 2 or 3 lines ("Cutting calories makes a slow thyroid slower").
5. **Bridge 2: why conventional medicine misses it.** One heading and 2 or 3 lines on the gap ("Most standard
   panels check TSH only", "15 minute visits leave no time to ask why"). Then what functional testing often finds,
   as green checks, with the lab screenshot under it if there is one. Never name a lab company or test brand.
   Respectful, never bashing doctors: the point is the gap, not the people.
6. **Proof: client-win screenshots.** Right before the CTA. Real screenshots of client wins (texts, DMs, reviews,
   before and after numbers), names and faces hidden, in their own white frame. One or two screenshots, a short
   heading like "What my clients say".
7. **CTA.** Comment a word, or tap the button. One line of bridge ("This is fixable. Here's how to start") can sit
   above it on the same screen.

`check` enforces the parts it can see: a callout on screen 1, the hook screen over by about 4 seconds when it
has no image, an image (the proof screenshot) on the screen before the CTA, and a CTA on the last screen. If the
practitioner truly has no client-win screenshots yet, set `"proof": "none"` in `ad.json` and say so to her: the ad
is weaker without it.

**Words**
- Read time: about 3 words a second plus a beat. `check` flags a screen too short for its words.
- The practitioner's voice, plainly. No em dashes or en dashes (`check` flags them), no hype words, no medical
  promises ("cure", "guaranteed"). Say "often", "many of my clients", "can".

## The steps

1. **Intake.** Ask for: the clip (or two), the condition and niche, the offer and CTA word, credentials and one
   trust line (people helped, years, training), a before and after if there is one, client-win screenshots, and
   lab screenshots. If the creator has an ads playbook or talking points doc, read it.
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
