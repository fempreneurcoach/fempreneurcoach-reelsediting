---
description: Build your Fempreneur Reels style from your brand and the videos you like, or change it later
---
Use the reels skill to work on the creator's style pack.

- No style yet (`$FEMPRENEUR_REELS_HOME/style/style.json` missing; default home `~/fempreneur-reels`): run onboarding from the
  start (`onboarding/ONBOARDING.md` in the skill): brand file, then 2 or 3 videos they like, then the style board
  for them to approve. If setup hasn't printed READY on this computer yet, run it first.
- A style already exists: show them their current board and ask what they'd like to change, then follow onboarding
  steps 4 and 5 on the current pack. Only start over if they ask to.

Anything they wrote after the command: $ARGUMENTS

The board has a notes box per section and an approve tick; they paste their notes back with "Copy notes for
Claude". Apply the notes and show the board again until it comes back APPROVED.

When they approve, say in one line that their style is saved and every video from now on uses it. Then design the
first reel with them before any editing: which format (talking head, b-roll, b-roll ad, carousel), then which style
inside it (for a talking head: a named style from the guide's Styles tab by vibe, or plain hi-fi, lo-fi or
showcase). Only then ask for the clip and run `/fempreneur-reels:reels`.
