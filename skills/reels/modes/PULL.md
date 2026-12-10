# Pull Reels: the reels hiding inside a long video

The creator hands over one long video they already made (a Live replay, podcast, webinar, course lesson, YouTube
video, a sales call they have permission to use) and gets back a ranked shortlist of moments that work as reels on
their own. They pick; each pick becomes a normal project in any mode (hi-fi, lo-fi or showcase) and goes through the
usual storyboard and render. The long video itself is never edited.

Script: `pipeline/pull.py` (three commands: `listen`, `sheet`, `make`). Folder: `HOME/pulls/<slug>/`.

## 1. Listen
- Ask for the video (a file, or a link to their own upload) and a short slug. Links: only the creator's own videos
  or ones they have the rights to; say so once if the link looks like someone else's.
- `PY KIT/pipeline/pull.py listen <slug> "<file or link>"`. Transcription runs once and is cached; an hour of video
  takes several minutes. Say so in one line before it starts.
- Read `transcript.md` in full. Every line is `number [time] (pause after) words`.

## 2. Find the moments
Read the whole transcript before choosing anything. A good pull is a moment a stranger can watch cold, with no
context from the rest of the video, and come away with one complete thing: a lesson, a story, an opinion, a number.

**Start** on a line that works as the first thing someone hears. The best openers are a claim ("Most coaches
price backwards"), a question the viewer has ("How do you get your first ten clients?"), a number, a confession,
or the middle of a story at its most interesting point. Skip warm-ups: "so", "and um", "like I said",
"great question". If the strongest line comes late, a candidate may open on it and then go back to the setup
(two ranges, the hook first).

**End** on the payoff: the answer, the punchline, the last step, the lesson of the story. End on a sentence
with a real pause after it, never mid-thought and never on "so yeah".

**Cut out** what a stranger doesn't need: a tangent, a repeat, chat shout-outs, "can you all hear me". A
candidate may be several ranges; keep it to at most four, and never cut inside a sentence.

**Length**: 20 to 90 seconds of kept audio. 30 to 60 is the sweet spot. A longer moment that can't be cut
shorter without losing its point can run to 2 minutes; say so.

**Reject** anything that leans on what came before ("as I mentioned", "that second point"), names someone the
viewer won't know without explaining them, or needs a slide or screen share the viewer can't see (unless the
screen is in the video and the mode can show it). Reject anything that reveals private client details.

**Score** each candidate 1 to 5 on four things, and rank by the total:
- **hook**: would the first line stop a scroll on its own?
- **standalone**: does it make complete sense with zero context?
- **payoff**: does it end on something worth having watched for?
- **share**: would the creator's audience save it or send it to someone?

Aim for 5 to 10 candidates per hour of video, never padding the list with weak ones. If the video has fewer
good moments, say so and offer the few it has. Spread them through the video and across topics, and point out
any two that would work as a series.

Write `HOME/pulls/<slug>/candidates.json` (shape in `pipeline/pull.py`), ranges in source seconds taken from the
sentence times: start about 0.05 s before the first word, end in the pause after the last.

## 3. Show the shortlist
- `PY KIT/pipeline/pull.py sheet <slug>`: one contact sheet per candidate (its opening, middle and closing
  frames) and `sheets/all.jpg`. Look at them: drop any candidate whose frames show a slide, a guest who isn't
  framed, or the creator off camera for most of it, unless the mode can carry that.
- Show the creator the list, best first, one block each: the title, length, the hook line as said, one line on
  why it works, its scores, and its frames. Then ask which ones to make and in which mode. Suggest a mode per
  pick from the footage: a locked-off 4K or webcam podcast suits hi-fi; a phone Live suits lo-fi; a moment with
  a lot to show suits showcase.

## 4. Make
- For each pick: `PY KIT/pipeline/pull.py make <slug> <id> --mode <mode> [<project slug>] ["Title"]`. It
  scaffolds the project with `KEEP` set to the candidate's ranges and the source being the long video.
- Then the normal edit from step 2 of `SKILL.md` (Cut): refine the edges with silencedetect inside those
  ranges, measure `FRAMES` on this video (a landscape podcast needs its 9:16 crop moved onto the speaker; with two
  people on camera, use one `FRAMES` entry per person and switch them with `SHOTS`), then beats, storyboard and
  render.
- Several picks: build each one's storyboard, then show them together so the creator reviews them in one go.
