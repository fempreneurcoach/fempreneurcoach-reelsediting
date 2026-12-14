"""B-roll Ads: one continuous clip under timed screens of white rounded boxes with black text.

  python3 adbroll.py new <slug> <clip> [<clip> ...] [--social]   make HOME/ads/<slug>/ad.json from a starter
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


LOOK = {"name": "ad"}      # set by load(): "ad" (white boxes, black text, Inter) or "social" (the creator's own pack)


def pack_font(role):
    """the creator's display or text face from HOME/style (social look only), or None"""
    try:
        S = json.load(open(os.path.join(HOME, "style", "style.json")))
        f = S["fonts"][role]
        name = f"{f['family'].replace(' ', '')}-{'italic' if f.get('italic') else 'normal'}-{f.get('weight', 400)}.ttf"
        path = os.path.join(HOME, "style", "fonts", name)
        return path if os.path.exists(path) else None
    except (OSError, KeyError, ValueError):
        return None


def font(weight, size):
    from PIL import ImageFont
    if LOOK["name"] == "social":
        path = pack_font("display" if weight == "ExtraBold" else "text")
        if path:
            return ImageFont.truetype(path, size)
    return ImageFont.truetype(os.path.join(FONTS, f"Inter-{weight}.otf"), size)


def ad_dir(slug):
    d = os.path.join(ADS, slug)
    if not os.path.isdir(d):
        sys.exit(f"no ad called {slug} in {ADS}")
    return d


def load(slug):
    d = ad_dir(slug)
    A = json.load(open(os.path.join(d, "ad.json")))
    LOOK["name"] = A.get("look", "ad")
    t = 0.0
    for s in A["screens"]:
        s["at"] = t
        t = s["until"]
    return d, A


PHOTO = (".jpg", ".jpeg", ".png", ".webp", ".heic")


def is_photo(path):
    return path.lower().endswith(PHOTO)


def ffprobe_dur(path):
    if is_photo(path):          # a still photo holds for as long as its "length" says
        return 3600.0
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


def shadow_text(img, xy, text, f):
    """a soft dark shadow under white text without a box, so it reads on any footage"""
    from PIL import Image, ImageDraw, ImageFilter
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 2, xy[1] + 4), text, font=f, fill=(0, 0, 0, 170), stroke_width=3,
                            stroke_fill=(0, 0, 0, 170))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))


def render_screen(screen, d):
    """one transparent 1080x1920 png: the screen's boxes stacked and centred on the text zone"""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    boxes = []
    for b in screen["blocks"]:
        boxes.append((b, boxes_for(b, dr, d)))
    total = sum(h for _, bs in boxes for (_, _, _, h) in bs) + GAP * (sum(len(bs) for _, bs in boxes) - 1) \
        + 16 * (len(boxes) - 1)
    mid = (ZONE[0] + ZONE[1]) / 2
    y = int(max(160, min(mid - total / 2, H - 300 - total)))
    top = y
    for b, bs in boxes:
        boxed = LOOK["name"] == "ad" or b.get("box", b["type"] in ("callout", "checklist", "image"))
        ink = (10, 10, 10) if boxed else (255, 255, 255)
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
                if boxed:
                    dr.rounded_rectangle([x, y, x + w, y + h], radius=RADIUS, fill="white")
                yy = y + PAD_Y
                if mark and mark != "none":
                    draw_mark(dr, mark, x + PAD_X, yy + 2, sz)
                for l in lines:
                    if kind in ("heading", "callout", "cta") and not indent:
                        lx = x + (w - dr.textlength(l, font=f)) / 2
                    else:
                        lx = x + PAD_X + indent
                    if not boxed:
                        shadow_text(img, (lx, yy - 2), l, f)
                    dr.text((lx, yy - 2), l, font=f, fill=ink)
                    yy += sz + lg
            y += h + GAP
        y += 16
    return img, (top, y - GAP - 16)


# ---------- the clip ----------

def base_filter(A, d, n_in=0):
    """ffmpeg inputs and filter for the clip(s): cover 1080x1920, the face in the top half, silent, exact length"""
    clips = A["clips"][:2] if LOOK["name"] == "ad" else A["clips"]
    dur = float(A["duration"])
    ins, parts = [], []
    left = dur
    for i, c in enumerate(clips):
        src = os.path.join(d, c["src"])
        take = left if i == len(clips) - 1 else min(left, float(c.get("length", ffprobe_dur(src) - c.get("start", 0))))
        if is_photo(src):
            ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{take:.3f}", "-i", src]
        else:
            ins += ["-ss", str(c.get("start", 0)), "-t", f"{take:.3f}", "-i", src]
        fy = float(c.get("focus_y", 0.35))
        zoom = float(c.get("zoom", 1.0))
        parts.append(
            f"[{n_in + i}:v]scale={int(W * zoom)}:{int(H * zoom)}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H}:(iw-{W})/2:(ih-{H})*{fy:.3f},setsar=1,fps={FPS},format=yuv420p[c{i}]")
        left -= take
    if len(clips) > 1:
        parts.append("".join(f"[c{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[base]")
    else:
        parts.append("[c0]null[base]")
    return ins, parts


# ---------- commands ----------

STARTER = {
    "clips": [{"src": "", "start": 0.0, "focus_y": 0.35}],
    "duration": 30,
    "screens": [
        {"until": 3.0, "blocks": [
            {"type": "callout", "text": "CONDITION?"},
            {"type": "heading", "text": "The hook line"}]},
        {"until": 7.0, "blocks": [
            {"type": "text", "text": "Name, credentials"},
            {"type": "text", "text": "One trust line: people helped, years, training"}]},
        {"until": 11.5, "blocks": [
            {"type": "heading", "text": "If you're dealing with"},
            {"type": "list", "mark": "x", "items": ["Symptom one", "Symptom two", "Symptom three"]}]},
        {"until": 16.0, "blocks": [
            {"type": "heading", "text": "You've been told to"},
            {"type": "list", "mark": "x", "items": ["What they're doing", "that isn't working"]}]},
        {"until": 21.0, "blocks": [
            {"type": "heading", "text": "Why standard care misses it"},
            {"type": "list", "mark": "check", "items": ["What testing often finds", "Finding two"]}]},
        {"until": 25.0, "blocks": [
            {"type": "heading", "text": "What my clients say"},
            {"type": "image", "src": "assets/client-win.jpg", "height": 420}]},
        {"until": 30.0, "blocks": [
            {"type": "text", "text": "This is fixable"},
            {"type": "cta", "text": "Comment WORD and I'll send you the details"}]},
    ],
}


def cmd_new(slug, *clips):
    social = "--social" in clips
    clips = [c for c in clips if c != "--social"]
    d = os.path.join(ADS, slug)
    if os.path.exists(os.path.join(d, "ad.json")):
        sys.exit(f"{d}/ad.json already exists")
    os.makedirs(os.path.join(d, "assets"), exist_ok=True)
    A = json.loads(json.dumps(STARTER))
    A["clips"] = []
    for c in (clips if social else clips[:2]):
        c = os.path.abspath(os.path.expanduser(c))
        dst = os.path.join(d, "assets", os.path.basename(c))
        if not os.path.exists(dst):
            try:
                os.link(c, dst)
            except OSError:
                shutil.copy2(c, dst)
        A["clips"].append({"src": os.path.relpath(dst, d), "start": 0.0, "focus_y": 0.35})
    if social:
        A["look"] = "social"
        A["duration"] = 9
        A["screens"] = [{"until": 9, "blocks": [
            {"type": "heading", "text": "The hook line", "box": True},
            {"type": "list", "mark": "dot", "items": ["Point one", "Point two", "Point three"]}]}]
        for c in A["clips"][:-1]:
            c["length"] = 2.5 if is_photo(c["src"]) else 2.0
        if all(is_photo(c["src"]) for c in A["clips"]):     # a photo reel: each photo holds 2.5s
            A["duration"] = max(5, round(2.5 * len(A["clips"]), 1))
            A["screens"][0]["until"] = A["duration"]
    json.dump(A, open(os.path.join(d, "ad.json"), "w"), indent=2, ensure_ascii=False)
    for c in A["clips"]:
        src = os.path.join(d, c["src"])
        print(f"clip {c['src']}: " + ("photo" if is_photo(src) else f"{ffprobe_dur(src):.1f}s"))
    print(f"AD {d}/ad.json")


BANNED = [("—", "an em dash"), ("–", "an en dash"), (" - ", "a spaced hyphen used as a dash")]


def problems(d, A):
    out = []
    dur = float(A["duration"])
    ad = LOOK["name"] == "ad"
    if ad and not 24 <= dur <= 30:
        out.append(f"length {dur:.1f}s: keep B-roll ads between 24 and 30 seconds")
    if not ad and not 5 <= dur <= 90:
        out.append(f"length {dur:.1f}s: keep b-roll reels between 5 and 90 seconds")
    if ad and not 1 <= len(A["clips"]) <= 2:
        out.append("use one continuous clip (two at most)")
    for k in ("voice", "music"):
        if A.get(k) and not os.path.exists(os.path.join(d, A[k])):
            out.append(f"{k} missing: {A[k]}")
    for c in A["clips"]:
        p = os.path.join(d, c["src"])
        if not os.path.exists(p):
            out.append(f"clip missing: {c['src']}")
    have = sum(float(c.get("length", 0)) for c in A["clips"][:-1]) if len(A["clips"]) > 1 else 0
    last = A["clips"][-1] if A["clips"] else None
    if len(A["clips"]) > 1 and last and os.path.exists(os.path.join(d, last["src"])):
        if any("length" not in c for c in A["clips"][:-1]):
            out.append("every clip but the last needs a length (seconds it plays)")
        rest = ffprobe_dur(os.path.join(d, last["src"])) - last.get("start", 0)
        if have + rest + 0.05 < dur:
            out.append(f"the clips have {have + rest:.1f}s, the video needs {dur:.1f}s: add a clip or shorten")
    if len(A["clips"]) == 1 and A["clips"] and os.path.exists(os.path.join(d, A["clips"][0]["src"])):
        have = ffprobe_dur(os.path.join(d, A["clips"][0]["src"])) - A["clips"][0].get("start", 0)
        if have + 0.05 < dur:
            out.append(f"the clip has {have:.1f}s after its start, the ad needs {dur:.1f}s: add a second clip or "
                       "shorten (never slow it down, freeze or reverse it)")
    if ad and A["screens"]:
        sc = A["screens"]
        kinds = lambda s: [b["type"] for b in s["blocks"]]
        if "callout" not in kinds(sc[0]):
            out.append("screen 1: the hook needs the callout (who it is for)")
        if "image" not in kinds(sc[0]) and sc[0]["until"] > 4.05:
            out.append(f"screen 1: the hook runs to {sc[0]['until']}s: land it in the first 3 to 4 seconds")
        if "cta" not in kinds(sc[-1]):
            out.append("the last screen needs the CTA")
        if A.get("proof") != "none" and (len(sc) < 2 or "image" not in kinds(sc[-2]) + kinds(sc[-1])):
            out.append("the screen before the CTA needs a client-win screenshot (an image block), "
                       "or set \"proof\": \"none\" if there is none yet")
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
                    out.append(f"screen {i}: {name} in \"{txt.strip()[:40]}\": the house style uses none")
            if b["type"] == "image" and not os.path.exists(os.path.join(d, b["src"])):
                out.append(f"screen {i}: image missing: {b['src']}")
        need = 1.2 + words / 3.2
        if length + 0.05 < need:
            out.append(f"screen {i}: {words} words in {length:.1f}s, needs about {need:.1f}s to read")
        if length < 2.5:
            out.append(f"screen {i}: {length:.1f}s is too short to land")
        img, (top, bot) = render_screen(s, d)
        if not ad:
            continue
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
    seek = [] if is_photo(src) else ["-ss", f"{t:.2f}"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *seek, "-i", src, "-frames:v", "1", "-vf",
                    f"scale={int(W * zoom)}:{int(H * zoom)}:force_original_aspect_ratio=increase,"
                    f"crop={W}:{H}:(iw-{W})/2:(ih-{H})*{fy:.3f}", out], check=True)


def source_time(A, d, t):
    """which clip and second the ad shows at ad time t"""
    left = t
    for i, c in enumerate(A["clips"]):
        src = os.path.join(d, c["src"])
        have = float(c.get("length", ffprobe_dur(src) - c.get("start", 0)))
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


def caption_track(A, d, work):
    """word-by-word captions from the voiceover: Whisper words in groups of up to 3, a png per group, joined into
    one overlay stream with ffmpeg's concat list (blank between groups)"""
    from PIL import Image, ImageDraw
    from pull import transcribe
    words = transcribe(os.path.join(d, A["voice"]), d)
    groups, cur = [], []
    for i, (a, b, w) in enumerate(words):
        cur.append((a, b, w))
        gap = words[i + 1][0] - b if i + 1 < len(words) else 9
        if len(cur) == 3 or gap > 0.35 or w.strip().endswith((".", "?", "!", ",")):
            groups.append((cur[0][0], cur[-1][1] if gap > 0.35 else words[i + 1][0] if i + 1 < len(words) else b,
                           "".join(x[2] for x in cur).strip()))
            cur = []
    capdir = os.path.join(work, "captions")
    os.makedirs(capdir, exist_ok=True)
    blank = os.path.join(capdir, "blank.png")
    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
    f = font("ExtraBold", 64)
    lines, t = [], 0.0
    y = int(A.get("caption_y", 1240))
    for j, (a, b, text) in enumerate(groups):
        if a > t:
            lines += [f"file '{blank}'", f"duration {a - t:.3f}"]
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        x = (W - dr.textlength(text, font=f)) / 2
        shadow_text(img, (x, y), text, f)
        dr.text((x, y), text, font=f, fill=(255, 255, 255))
        png = os.path.join(capdir, f"c{j:04d}.png")
        img.save(png)
        lines += [f"file '{png}'", f"duration {max(0.05, b - a):.3f}"]
        t = b
    lines += [f"file '{blank}'", f"duration {max(0.05, float(A['duration']) - t):.3f}", f"file '{blank}'"]
    lst = os.path.join(capdir, "list.txt")
    open(lst, "w").write("\n".join(lines) + "\n")
    return lst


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
    n = len(A["clips"][:2] if LOOK["name"] == "ad" else A["clips"])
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
    k = n + len(A["screens"])
    if A.get("voice") and A.get("captions"):
        lst = caption_track(A, d, work)
        ins += ["-f", "concat", "-safe", "0", "-i", lst]
        parts.append(f"[{k}:v]format=rgba,fps={FPS}[cap]")
        parts.append(f"[{last}][cap]overlay=0:0:eof_action=pass[vcap]")
        last, k = "vcap", k + 1
    audio = []
    if A.get("voice"):
        ins += ["-i", os.path.join(d, A["voice"])]
        audio.append(f"[{k}:a]volume=1.0[a{len(audio)}]")
        k += 1
    if A.get("music"):
        ins += ["-stream_loop", "-1", "-i", os.path.join(d, A["music"])]
        vol = A.get("music_volume", 0.12 if A.get("voice") else 0.8)
        audio.append(f"[{k}:a]volume={vol}[a{len(audio)}]")
        k += 1
    amap = []
    if audio:
        parts += audio
        parts.append("".join(f"[a{i}]" for i in range(len(audio))) +
                     f"amix=inputs={len(audio)}:normalize=0,apad[aout]" if len(audio) > 1 else "[a0]apad[aout]")
        amap = ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    out = os.path.join(d, "out")
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, f"{slug}.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(parts), "-map", f"[{last}]", *amap,
           "-t", f"{float(A['duration']):.3f}", *([] if amap else ["-an"]), "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-r", str(FPS), dst]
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
            sys.exit("new <slug> <clip> [<clip2> ...] [--social]")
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
