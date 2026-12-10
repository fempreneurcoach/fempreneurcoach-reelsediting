#!/usr/bin/env python3
"""Pull: find the reels hiding inside one long video (a Live replay, podcast, webinar, course lesson, YouTube video).

Three steps, each its own command:
  PY pipeline/pull.py listen <slug> <video file or link>
      Brings the video in (a link is downloaded with yt-dlp: only the creator's own videos), transcribes all of it
      once with word times, and writes HOME/pulls/<slug>/: sentences.json (numbered sentences with times and pauses),
      transcript.md (the same, readable, one sentence a line with its number and time) and source.txt.
  PY pipeline/pull.py sheet <slug> [candidates.json]
      After candidates.json is written (see modes/PULL.md): a contact sheet per candidate (the frames at its
      first line, middle and last line) -> HOME/pulls/<slug>/sheets/<id>.jpg, plus all.jpg with every candidate.
  PY pipeline/pull.py make <slug> <candidate id> --mode hifi|lofi|showcase [<project slug>] ["Title"]
      Turns one candidate into a normal project (pipeline/new.py), with KEEP already set to its ranges and the
      transcript's names in PROMPT. From there it is the usual edit: cut, beats, storyboard, render.

candidates.json: [{"id": "c1", "title": "...", "hook": "the opening line, as said", "ranges": [[start, end], ...],
                   "why": "...", "scores": {"hook": 1-5, "standalone": 1-5, "payoff": 1-5, "share": 1-5}}]
Times are source seconds. A candidate may have several ranges (a tangent cut out of the middle).
"""
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, PY  # noqa: E402

PULLS = os.path.join(HOME, "pulls")
PAUSE = 0.55          # a silence this long between words ends a sentence even without punctuation
CHUNK = 600           # transcribe in 10-minute pieces so a 2-hour Live never holds the whole file in memory


def usage():
    sys.exit(__doc__)


def folder(slug):
    d = os.path.join(PULLS, slug)
    os.makedirs(d, exist_ok=True)
    return d


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        sys.exit(f"could not read {path}: is it a video file?")


def bring_in(src, d):
    """a local file is used where it is; a link is downloaded into the pull folder"""
    if re.match(r"https?://", src):
        print("downloading the video ...", flush=True)
        out = os.path.join(d, "source.%(ext)s")
        subprocess.run([sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=1920]+ba/b", "--merge-output-format", "mp4",
                        "-o", out, src], check=True)
        hits = [f for f in os.listdir(d) if f.startswith("source.") and not f.endswith(".txt")]
        if not hits:
            sys.exit("the download did not produce a video")
        return os.path.join(d, hits[0])
    path = os.path.abspath(os.path.expanduser(src))
    if not os.path.exists(path):
        sys.exit(f"video not found: {path}")
    return path


def transcribe(path, d):
    """all words of the video with source times, cached per 10-minute piece"""
    import numpy as np
    from scipy.io import wavfile
    from faster_whisper import WhisperModel
    work = os.path.join(d, "work")
    os.makedirs(work, exist_ok=True)
    cache_path = os.path.join(work, "words-v2.json")      # words keep Whisper's own spacing
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    total, model, words = duration(path), None, []
    t = 0.0
    while t < total:
        key = f"{t:.0f}"
        end = min(total, t + CHUNK)
        if key not in cache:
            if model is None:
                size = os.environ.get("FEMPRENEUR_REELS_WHISPER", "medium")
                print(f"transcribing with Whisper {size} (the very first run downloads the model) ...", flush=True)
                model = WhisperModel(size, compute_type="int8")
            print(f"  {t / 60:.0f}-{end / 60:.0f} min of {total / 60:.0f}", flush=True)
            wav = os.path.join(work, "piece.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-to", f"{end:.3f}", "-i", path,
                            "-ar", "16000", "-ac", "1", wav], check=True)
            sr, pcm = wavfile.read(wav)
            out, _ = model.transcribe(pcm.astype(np.float32) / 32768.0, language="en", word_timestamps=True,
                                      vad_filter=True, condition_on_previous_text=False)
            cache[key] = [[round(w.start + t, 3), round(w.end + t, 3), w.word] for s in out for w in s.words]
            json.dump(cache, open(cache_path, "w"))
        words += cache[key]
        t = end
    return words


def sentences(words):
    """words -> sentences: split on . ? ! and on any pause of PAUSE or longer"""
    out, cur = [], []
    for i, (a, b, w) in enumerate(words):
        cur.append((a, b, w))
        gap = words[i + 1][0] - b if i + 1 < len(words) else 99
        if w.strip().endswith((".", "?", "!")) or gap >= PAUSE:
            out.append(dict(n=len(out) + 1, start=cur[0][0], end=cur[-1][1], text="".join(x[2] for x in cur).strip(),
                            pause_after=round(min(gap, 99), 2)))
            cur = []
    return out


def stamp(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:04.1f}" if t >= 3600 else f"{int(t // 60)}:{t % 60:04.1f}"


def listen(slug, src):
    d = folder(slug)
    path = bring_in(src, d)
    open(os.path.join(d, "source.txt"), "w").write(path + "\n")
    ss = sentences(transcribe(path, d))
    json.dump(ss, open(os.path.join(d, "sentences.json"), "w"), indent=1)
    with open(os.path.join(d, "transcript.md"), "w") as fh:
        fh.write(f"# {os.path.basename(path)} ({stamp(duration(path))})\n\n")
        fh.write("Each line: sentence number, start time, the pause after it in seconds, then the words.\n\n")
        for s in ss:
            fh.write(f"{s['n']:>4} [{stamp(s['start'])}] ({s['pause_after']:.1f}s) {s['text']}\n")
    print(f"{len(ss)} sentences -> {os.path.join(d, 'transcript.md')}")


def grab(path, t, out, w=360):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1",
                    "-vf", f"scale={w}:-2", out], check=True)


def sheet(slug, cands_path=None):
    from PIL import Image, ImageDraw
    d = folder(slug)
    path = open(os.path.join(d, "source.txt")).read().strip()
    cands = json.load(open(cands_path or os.path.join(d, "candidates.json")))
    os.makedirs(os.path.join(d, "sheets"), exist_ok=True)
    rows = []
    for c in cands:
        rs = c["ranges"]
        times = [rs[0][0] + 0.4, (rs[0][0] + rs[-1][1]) / 2, max(rs[-1][1] - 0.6, rs[0][0])]
        tiles = []
        for i, t in enumerate(times):
            f = os.path.join(d, "work", f"{c['id']}-{i}.jpg")
            os.makedirs(os.path.dirname(f), exist_ok=True)
            grab(path, t, f)
            tiles.append(Image.open(f).convert("RGB"))
        h = max(im.height for im in tiles)
        row = Image.new("RGB", (sum(im.width for im in tiles) + 20 * (len(tiles) + 1), h + 70), "white")
        x = 20
        for im in tiles:
            row.paste(im, (x, 50))
            x += im.width + 20
        length = sum(b - a for a, b in rs)
        ImageDraw.Draw(row).text((20, 14), f"{c['id']}  {c.get('title', '')}  ({length:.0f}s)", fill="black")
        row.save(os.path.join(d, "sheets", f"{c['id']}.jpg"), quality=88)
        rows.append(row)
    if rows:
        W = max(r.width for r in rows)
        allim = Image.new("RGB", (W, sum(r.height for r in rows)), "white")
        y = 0
        for r in rows:
            allim.paste(r, (0, y))
            y += r.height
        allim.save(os.path.join(d, "sheets", "all.jpg"), quality=85)
    print(os.path.join(d, "sheets"))


def make(slug, cid, mode, project_slug=None, title=None):
    d = folder(slug)
    path = open(os.path.join(d, "source.txt")).read().strip()
    cands = {c["id"]: c for c in json.load(open(os.path.join(d, "candidates.json")))}
    if cid not in cands:
        sys.exit(f"no candidate {cid}: the ids are {', '.join(cands)}")
    c = cands[cid]
    project_slug = project_slug or f"{slug}-{cid}"
    title = title or c.get("title") or project_slug
    new = os.path.join(os.path.dirname(os.path.abspath(__file__)), "new.py")
    r = subprocess.run([PY if os.path.exists(PY) else sys.executable, new, project_slug, path, title, "--mode", mode],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    project = r.stdout.strip().splitlines()[-1]
    edit = os.path.join(project, "edit.py")
    s = open(edit).read()
    keep = ", ".join(f"({a:.3f}, {b:.3f})" for a, b in c["ranges"])
    s = s.replace("KEEP = []", f"KEEP = [{keep}]      # pulled from {slug} ({cid}): refine the edges with silencedetect", 1)
    open(edit, "w").write(s)
    json.dump(dict(c, pull=slug, source=path), open(os.path.join(project, "pulled-from.json"), "w"), indent=1)
    print(project)


def main():
    a = [x for x in sys.argv[1:]]
    mode = None
    if "--mode" in a:
        i = a.index("--mode")
        mode = a[i + 1] if i + 1 < len(a) else None
        del a[i:i + 2]
    if len(a) < 2:
        usage()
    cmd = a[0]
    if cmd == "listen" and len(a) >= 3:
        listen(a[1], a[2])
    elif cmd == "sheet":
        sheet(a[1], a[2] if len(a) > 2 else None)
    elif cmd == "make" and len(a) >= 3:
        if mode not in ("hifi", "lofi", "showcase"):
            sys.exit("--mode hifi|lofi|showcase is required: the creator picks the mode, never guess it.")
        make(a[1], a[2], mode, a[3] if len(a) > 3 else None, a[4] if len(a) > 4 else None)
    else:
        usage()


if __name__ == "__main__":
    main()
