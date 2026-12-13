"""B-roll Ads: one continuous clip under timed screens of white rounded boxes with black text.

  python3 adbroll.py new <slug> <clip> [<clip2>]   make HOME/ads/<slug>/ad.json from a starter
  python3 adbroll.py check <slug>                  read the ad against the rules, print every problem
  python3 adbroll.py board <slug>                  stills of every screen + a page to comment on (board.html)
  python3 adbroll.py render <slug>                 the finished 1080x1920 silent mp4 in HOME/ads/<slug>/out/

ad.json, the one file that describes an ad:
  {
    "clips": [{"src": "clip.mp4", "start": 0.0, "focus_y": 0.35}],   one clip (two at most, a hard cut between)
    "duration": 27,                                                    seconds, 24 to 30
    "screens": [                                                       back to back, in order
      {"until": 5.5, "blocks": [
        {"type": "callout", "text": "Hashimoto's?"},                   small bold box above the heading
        {"type": "heading", "text": "Your labs came back normal"},
        {"type": "list", "mark": "x", "items": ["Tired after 8 hours", "Hair falling out"]},   x, check, dot or none
        {"type": "text", "text": "Plain line"},
        {"type": "image", "src": "proof.jpg", "height": 520},          a lab screenshot or proof photo
        {"type": "checklist", "title": "What we test", "items": ["Full thyroid panel", "Gut"]},
        {"type": "cta", "text": "Comment LABS and I'll send you the list"}
      ]}
    ]
  }
Paths in it are relative to the ad folder. A screen starts where the one before it ends (the first at 0).
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, KIT  # noqa: E402

W, H, FPS = 1080, 1920, 30
ADS = os.path.join(HOME, "ads")
FONTS = os.path.join(KIT, "ads", "fonts")
ZONE = (700, 1380)        # where the text lives: under the face, above the caption bar and buttons
MAXW = 920                # widest box
PAD_X, PAD_Y, GAP, RADIUS = 34, 20, 14, 22
MARK_COL = {"x": (226, 59, 59), "check": (32, 160, 90), "dot": (20, 20, 20)}


def font(weight, size):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(FONTS, f"Inter-{weight}.otf"), size)


def ad_dir(slug):
    d = os.path.join(ADS, slug)
    if not os.path.isdir(d):
        sys.exit(f"no ad called {slug} in {ADS}")
    return d


def load(slug):
    d = ad_dir(slug)
    A = json.load(open(os.path.join(d, "ad.json")))
    t = 0.0
    for s in A["screens"]:
        s["at"] = t
        t = s["until"]
    return d, A


def ffprobe_dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


# ---------- layout ----------

def wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


STYLE = {  # type: (weight, size, line gap)
    "callout": ("ExtraBold", 46, 10),
    "heading": ("ExtraBold", 66, 12),
    "text": ("SemiBold", 50, 10),
    "list": ("SemiBold", 50, 10),
    "cta": ("Bold", 50, 10),
    "checklist": ("SemiBold", 44, 10),
}


def boxes_for(block, draw, d):
    """the boxes one block makes: [(kind, payload, w, h)], each a white rounded box of its own"""
    from PIL import Image
    t = block["type"]
    out = []
    if t == "image":
        im = Image.open(os.path.join(d, block["src"])).convert("RGB")
        h = int(block.get("height", 480))
        w = int(im.width * h / im.height)
        if w > MAXW:
            w, h = MAXW, int(im.height * MAXW / im.width)
        out.append(("image", im.resize((w, h)), w + 2 * 12, h + 2 * 12))
        return out
    if t == "checklist":
        wt, sz, lg = STYLE[t]
        f, fb = font(wt, sz), font("ExtraBold", sz + 6)
        rows = [("title", wrap(draw, block.get("title", ""), fb, MAXW - 2 * PAD_X))] if block.get("title") else []
        for it in block["items"]:
            rows.append(("item", wrap(draw, it, f, MAXW - 2 * PAD_X - 62)))
        hgt = PAD_Y * 2
        for kind, lines in rows:
            hgt += len(lines) * (sz + 6 + lg) + 12
        out.append(("checklist", (rows, f, fb, sz, lg), MAXW, hgt))
        return out
    wt, sz, lg = STYLE[t]
    f = font(wt, sz)
    items = block["items"] if t == "list" else [block["text"]]
    mark = block.get("mark", "x") if t == "list" else None
    indent = 64 if mark and mark != "none" else 0
    for it in items:
        lines = wrap(draw, it, f, MAXW - 2 * PAD_X - indent)
        w = max(draw.textlength(l, font=f) for l in lines) + 2 * PAD_X + indent
        h = len(lines) * (sz + lg) - lg + 2 * PAD_Y + 8
        out.append((t, (lines, f, sz, lg, mark, indent), int(w), int(h)))
    return out


def draw_mark(draw, kind, x, y, s):
    c = MARK_COL.get(kind, (20, 20, 20))
    if kind == "x":
        draw.rounded_rectangle([x, y, x + s, y + s], radius=8, fill=c)
        m, wd = s * 0.28, max(5, s // 9)
        draw.line([x + m, y + m, x + s - m, y + s - m], fill="white", width=wd)
        draw.line([x + s - m, y + m, x + m, y + s - m], fill="white", width=wd)
    elif kind == "check":
        draw.rounded_rectangle([x, y, x + s, y + s], radius=8, fill=c)
        wd = max(5, s // 9)
        draw.line([x + s * 0.22, y + s * 0.52, x + s * 0.42, y + s * 0.72, x + s * 0.78, y + s * 0.3], fill="white",
                  width=wd, joint="curve")
    elif kind == "dot":
        r = s * 0.22
        cx, cy = x + s / 2, y + s / 2
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)


def render_screen(screen, d):
    """one transparent 1080x1920 png: the screen's boxes stacked and centred on the text zone"""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    boxes = []
    for b in screen["blocks"]:
        boxes.append((b["type"], boxes_for(b, dr, d)))
    total = sum(h for _, bs in boxes for (_, _, _, h) in bs) + GAP * (sum(len(bs) for _, bs in boxes) - 1) \
        + 16 * (len(boxes) - 1)
    mid = (ZONE[0] + ZONE[1]) / 2
    y = int(max(160, min(mid - total / 2, H - 300 - total)))
    top = y
    for t, bs in boxes:
        for kind, p, w, h in bs:
            x = (W - w) // 2
            if kind == "image":
                dr.rounded_rectangle([x, y, x + w, y + h], radius=RADIUS, fill="white")
                m = Image.new("L", p.size, 0)
                ImageDraw.Draw(m).rounded_rectangle([0, 0, p.width - 1, p.height - 1], radius=RADIUS - 8, fill=255)
                img.paste(p, (x + 12, y + 12), m)
            elif kind == "checklist":
                rows, f, fb, sz, lg = p
                dr.rounded_rectangle([x, y, x + w, y + h], radius=RADIUS, fill="white")
                yy = y + PAD_Y
                for rk, lines in rows:
                    for i, l in enumerate(lines):
                        if rk == "title":
                            dr.text((x + PAD_X, yy), l, font=fb, fill=(10, 10, 10))
                        else:
                            if i == 0:
                                draw_mark(dr, "check", x + PAD_X, yy + 4, sz)
                            dr.text((x + PAD_X + 62, yy), l, font=f, fill=(10, 10, 10))
                        yy += sz + 6 + lg
                    yy += 12
            else:
                lines, f, sz, lg, mark, indent = p
                dr.rounded_rectangle([x, y, x + w, y + h], radius=RADIUS, fill="white")
                yy = y + PAD_Y
                if mark and mark != "none":
                    draw_mark(dr, mark, x + PAD_X, yy + 2, sz)
                for l in lines:
                    if kind in ("heading", "callout", "cta") and not indent:
                        lx = x + (w - dr.textlength(l, font=f)) / 2
                    else:
                        lx = x + PAD_X + indent
                    dr.text((lx, yy - 2), l, font=f, fill=(10, 10, 10))
                    yy += sz + lg
            y += h + GAP
        y += 16
    return img, (top, y - GAP - 16)


# ---------- the clip ----------

def base_filter(A, d, n_in=0):
    """ffmpeg inputs and filter for the clip(s): cover 1080x1920, the face in the top half, silent, exact length"""
    clips = A["clips"][:2]
    dur = float(A["duration"])
    ins, parts = [], []
    left = dur
    for i, c in enumerate(clips):
        src = os.path.join(d, c["src"])
        take = left if i == len(clips) - 1 else min(left, float(c.get("length", ffprobe_dur(src) - c.get("start", 0))))
        ins += ["-ss", str(c.get("start", 0)), "-t", f"{take:.3f}", "-i", src]
        fy = float(c.get("focus_y", 0.35))
        zoom = float(c.get("zoom", 1.0))
        parts.append(
            f"[{n_in + i}:v]scale={int(W * zoom)}:{int(H * zoom)}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H}:(iw-{W})/2:(ih-{H})*{fy:.3f},setsar=1,fps={FPS},format=yuv420p[c{i}]")
        left -= take
    if len(clips) == 2:
        parts.append("[c0][c1]concat=n=2:v=1:a=0[base]")
    else:
        parts.append("[c0]null[base]")
    return ins, parts


# ---------- commands ----------

STARTER = {
    "clips": [{"src": "", "start": 0.0, "focus_y": 0.35}],
    "duration": 27,
    "screens": [
        {"until": 5.5, "blocks": [
            {"type": "callout", "text": "CONDITION?"},
            {"type": "heading", "text": "The curiosity hook goes here"},
            {"type": "text", "text": "Name, credentials"}]},
        {"until": 11.5, "blocks": [
            {"type": "heading", "text": "If you're dealing with"},
            {"type": "list", "mark": "x", "items": ["Symptom one", "Symptom two", "Symptom three", "Symptom four"]}]},
        {"until": 16.5, "blocks": [
            {"type": "heading", "text": "And you've been told"},
            {"type": "list", "mark": "x", "items": ["\"Your labs are normal\"", "\"It's just stress\""]}]},
        {"until": 22.0, "blocks": [
            {"type": "heading", "text": "What functional labs often find"},
            {"type": "list", "mark": "check", "items": ["Finding one", "Finding two", "Finding three"]}]},
        {"until": 27.0, "blocks": [
            {"type": "heading", "text": "The bridge line"},
            {"type": "cta", "text": "Comment WORD and I'll send you the details"}]},
    ],
}


def cmd_new(slug, *clips):
    d = os.path.join(ADS, slug)
    if os.path.exists(os.path.join(d, "ad.json")):
        sys.exit(f"{d}/ad.json already exists")
    os.makedirs(os.path.join(d, "assets"), exist_ok=True)
    A = json.loads(json.dumps(STARTER))
    A["clips"] = []
    for c in clips[:2]:
        c = os.path.abspath(os.path.expanduser(c))
        dst = os.path.join(d, "assets", os.path.basename(c))
        if not os.path.exists(dst):
            try:
                os.link(c, dst)
            except OSError:
                shutil.copy2(c, dst)
        A["clips"].append({"src": os.path.relpath(dst, d), "start": 0.0, "focus_y": 0.35})
    json.dump(A, open(os.path.join(d, "ad.json"), "w"), indent=2, ensure_ascii=False)
    for c in A["clips"]:
        print(f"clip {c['src']}: {ffprobe_dur(os.path.join(d, c['src'])):.1f}s")
    print(f"AD {d}/ad.json")


BANNED = [("—", "an em dash"), ("–", "an en dash"), (" - ", "a spaced hyphen used as a dash")]


def problems(d, A):
    out = []
    dur = float(A["duration"])
    if not 24 <= dur <= 30:
        out.append(f"length {dur:.1f}s: keep B-roll ads between 24 and 30 seconds")
    if not 1 <= len(A["clips"]) <= 2:
        out.append("use one continuous clip (two at most)")
    for c in A["clips"]:
        p = os.path.join(d, c["src"])
        if not os.path.exists(p):
            out.append(f"clip missing: {c['src']}")
    if len(A["clips"]) == 1 and A["clips"] and os.path.exists(os.path.join(d, A["clips"][0]["src"])):
        have = ffprobe_dur(os.path.join(d, A["clips"][0]["src"])) - A["clips"][0].get("start", 0)
        if have + 0.05 < dur:
            out.append(f"the clip has {have:.1f}s after its start, the ad needs {dur:.1f}s: add a second clip or "
                       "shorten (never slow it down, freeze or reverse it)")
    if abs(A["screens"][-1]["until"] - dur) > 0.05:
        out.append(f"the last screen ends at {A['screens'][-1]['until']}s, the ad at {dur}s")
    for i, s in enumerate(A["screens"], 1):
        length = s["until"] - s["at"]
        words = 0
        for b in s["blocks"]:
            txt = " ".join(b.get("items", [])) + " " + b.get("text", "") + " " + b.get("title", "")
            words += len(txt.split())
            for ch, name in BANNED:
                if ch in txt:
                    out.append(f"screen {i}: {name} in \"{txt.strip()[:40]}\": Lu's voice uses none")
            if b["type"] == "image" and not os.path.exists(os.path.join(d, b["src"])):
                out.append(f"screen {i}: image missing: {b['src']}")
        need = 1.2 + words / 3.2
        if length + 0.05 < need:
            out.append(f"screen {i}: {words} words in {length:.1f}s, needs about {need:.1f}s to read")
        if length < 2.5:
            out.append(f"screen {i}: {length:.1f}s is too short to land")
        img, (top, bot) = render_screen(s, d)
        if top < 560:
            out.append(f"screen {i}: the text starts at y {top}, over the face (keep it under 700): split the screen")
        if bot > 1500:
            out.append(f"screen {i}: the text ends at y {bot}, under the buttons and caption: split the screen")
    return out


def cmd_check(slug):
    d, A = load(slug)
    p = problems(d, A)
    for x in p:
        print("PROBLEM", x)
    print("CHECK OK" if not p else f"CHECK {len(p)} problem(s)")
    return p


def frame_at(src, t, out, c):
    fy = float(c.get("focus_y", 0.35))
    zoom = float(c.get("zoom", 1.0))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf",
                    f"scale={int(W * zoom)}:{int(H * zoom)}:force_original_aspect_ratio=increase,"
                    f"crop={W}:{H}:(iw-{W})/2:(ih-{H})*{fy:.3f}", out], check=True)


def source_time(A, d, t):
    """which clip and second the ad shows at ad time t"""
    left = t
    for i, c in enumerate(A["clips"]):
        src = os.path.join(d, c["src"])
        have = ffprobe_dur(src) - c.get("start", 0)
        if left < have or i == len(A["clips"]) - 1:
            return c, src, c.get("start", 0) + left
        left -= have
    return None


def cmd_board(slug):
    from PIL import Image
    d, A = load(slug)
    bd = os.path.join(d, "board")
    os.makedirs(bd, exist_ok=True)
    cards = []
    for i, s in enumerate(A["screens"], 1):
        mid = (s["at"] + s["until"]) / 2
        c, src, st = source_time(A, d, mid)
        bg = os.path.join(bd, f"bg{i}.jpg")
        frame_at(src, st, bg, c)
        ov, _ = render_screen(s, d)
        im = Image.open(bg).convert("RGBA")
        im.alpha_composite(ov)
        im.convert("RGB").resize((360, 640)).save(os.path.join(bd, f"screen{i}.jpg"), quality=88)
        os.remove(bg)
        text = []
        for b in s["blocks"]:
            if b["type"] == "image":
                text.append(f"[image: {b['src']}]")
            else:
                if b.get("title"):
                    text.append(b["title"])
                if b.get("text"):
                    text.append(b["text"])
                text += [("x " if b.get("mark") == "x" else "+ " if b["type"] == "checklist" or b.get("mark") == "check"
                          else "- ") + it for it in b.get("items", [])]
        cards.append((i, s["at"], s["until"], text))
    p = problems(d, A)
    tpl = open(os.path.join(KIT, "ads", "board.html")).read()
    rows = "".join(
        f'<article class="scr"><img src="screen{i}.jpg" alt="screen {i}"><div class="meta"><b>Screen {i}</b>'
        f'<span>{a:.1f}s to {u:.1f}s</span></div><ul>{"".join(f"<li>{html.escape(t)}</li>" for t in txt)}</ul>'
        f'<textarea data-i="{i}" placeholder="Note for screen {i}"></textarea></article>'
        for i, a, u, txt in cards)
    probs = "".join(f"<li>{html.escape(x)}</li>" for x in p) or "<li class=ok>Every rule passes.</li>"
    page = tpl.replace("{{SLUG}}", html.escape(slug)).replace("{{ROWS}}", rows).replace("{{PROBLEMS}}", probs) \
        .replace("{{DUR}}", f"{float(A['duration']):.1f}")
    open(os.path.join(bd, "board.html"), "w").write(page)
    print(f"BOARD {bd}/board.html")


def cmd_render(slug):
    d, A = load(slug)
    p = problems(d, A)
    hard = [x for x in p if "missing" in x or "clip has" in x]
    if hard:
        for x in hard:
            print("PROBLEM", x)
        sys.exit("fix these first")
    work = os.path.join(d, "work")
    os.makedirs(work, exist_ok=True)
    ins, parts = base_filter(A, d)
    n = len(A["clips"][:2])
    last = "base"
    fade = 0.18
    for i, s in enumerate(A["screens"]):
        img, _ = render_screen(s, d)
        png = os.path.join(work, f"screen{i + 1}.png")
        img.save(png)
        ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{float(A['duration']):.3f}", "-i", png]
        k = n + i
        a, u = s["at"], s["until"]
        fin = "" if i == 0 else f",fade=t=in:st={a:.3f}:d={fade}:alpha=1"
        fout = "" if i == len(A["screens"]) - 1 else f",fade=t=out:st={u - fade:.3f}:d={fade}:alpha=1"
        parts.append(f"[{k}:v]format=rgba{fin}{fout}[o{i}]")
        parts.append(f"[{last}][o{i}]overlay=0:0:enable='between(t,{a:.3f},{u:.3f})'[v{i}]")
        last = f"v{i}"
    out = os.path.join(d, "out")
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, f"{slug}.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(parts), "-map", f"[{last}]",
           "-t", f"{float(A['duration']):.3f}", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-r", str(FPS), dst]
    subprocess.run(cmd, check=True)
    for x in p:
        print("NOTE", x)
    print(f"RENDERED {dst} ({ffprobe_dur(dst):.1f}s)")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    c, slug, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        sys.exit("slug: lowercase letters, digits and dashes")
    if c == "new":
        if not rest:
            sys.exit("new <slug> <clip> [<clip2>]")
        cmd_new(slug, *rest)
    elif c == "check":
        sys.exit(1 if cmd_check(slug) else 0)
    elif c == "board":
        cmd_board(slug)
    elif c == "render":
        cmd_render(slug)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
