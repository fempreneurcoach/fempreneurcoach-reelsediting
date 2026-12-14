#!/usr/bin/env python3
"""Carousels: Instagram / LinkedIn slide posts in the creator's style pack, laid out slide by slide.

  python3 carousel.py new <slug> [<photo> ...] [--size 4:5|1:1|9:16]   HOME/carousels/<slug>/carousel.json from a starter
  python3 carousel.py check <slug>              read it against the rules, print every problem
  python3 carousel.py board <slug>              every slide as a still + a page to comment on (board/board.html)
  python3 carousel.py render <slug>             the finished slides: out/01.png ... plus out/<slug>.pdf (LinkedIn)

carousel.json, the one file that describes a carousel:
  {
    "size": "4:5",                        4:5 (1080x1350, the Instagram default), 1:1 (1080x1080) or 9:16 (1080x1920)
    "style": "Editorial Serif Photos",    the style it was asked for (modes/STYLES.md), a note for Claude only
    "handle": "@you",                     footer, left; "" for none
    "numbers": true,                      footer, right: 2/8
    "slides": [                           in order; slide 1 is the cover
      {"layout": "cover", "ground": "photo", "image": "assets/1.jpg", "kicker": "GUT HEALTH", "title": "Why your iron won't stick"},
      {"layout": "photos3", "images": ["assets/1.jpg", "assets/2.jpg", "assets/3.jpg"], "title": "..."},
      {"layout": "text", "ground": "light", "title": "...", "text": "..."},
      {"layout": "list", "ground": "dark", "title": "...", "items": ["...", "..."], "mark": "number"},   number, check, x, dot
      {"layout": "stat", "ground": "accent", "stat": "9/10", "text": "..."},
      {"layout": "quote", "ground": "light", "text": "...", "by": "a client, 2026"},
      {"layout": "photo", "image": "assets/2.jpg", "caption": "..."},       full bleed, an optional caption box
      {"layout": "split", "image": "assets/3.jpg", "title": "...", "text": "..."},   photo top half, words under it
      {"layout": "notes", "title": "...", "items": ["...", "..."]},          a phone notes-app page
      {"layout": "cta", "ground": "dark", "title": "Save this for your next lab visit", "text": "Comment LABS ..."}
    ]
  }
Any slide also takes "align": "left|center" and "note" (for Claude only). Titles use the pack's display face, words its
text face, kickers and page numbers its mono face, so a carousel always wears the creator's style.
Grounds: light, dark, accent, photo (needs "image"). Paths are relative to the carousel folder.
"""
import html
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, KIT  # noqa: E402

CAROUSELS = os.path.join(HOME, "carousels")
SIZES = {"4:5": (1080, 1350), "1:1": (1080, 1080), "9:16": (1080, 1920)}
LAYOUTS = {"cover", "photos3", "text", "list", "stat", "quote", "photo", "split", "notes", "cta"}
M = 84                      # side margin
MAX_SLIDES = 20             # Instagram's limit
WORDS_PER_SLIDE = 60        # past this a slide stops being read


# ---------- the creator's pack ----------

def pack():
    try:
        return json.load(open(os.path.join(HOME, "style", "style.json")))
    except (OSError, ValueError):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from style import DEFAULT
        return DEFAULT


def rgba(c, alpha=255):
    c = c.strip()
    if c.startswith("#"):
        c = c.lstrip("#")
        if len(c) == 3:
            c = "".join(x * 2 for x in c)
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)
    if c.startswith("rgb"):
        v = [x.strip() for x in c[c.index("(") + 1:c.index(")")].split(",")]
        a = round(float(v[3]) * 255) if len(v) > 3 else alpha
        return (int(v[0]), int(v[1]), int(v[2]), a)
    return (0, 0, 0, alpha)


def font(S, role, size, weight=None):
    """the pack's face for a role, the nearest weight on disk, or a fallback"""
    from PIL import ImageFont
    f = S["fonts"].get(role) or S["fonts"]["text"]
    fam = f["family"].replace(" ", "")
    style = "italic" if f.get("italic") else "normal"
    want = weight or f.get("weight", 400)
    d = os.path.join(HOME, "style", "fonts")
    have = []
    if os.path.isdir(d):
        for n in os.listdir(d):
            if n.startswith(f"{fam}-{style}-") and n.endswith(".ttf"):
                try:
                    have.append(int(n.rsplit("-", 1)[1][:-4]))
                except ValueError:
                    pass
    if have:
        w = min(have, key=lambda x: abs(x - want))
        return ImageFont.truetype(os.path.join(d, f"{fam}-{style}-{w}.ttf"), size)
    inter = os.path.join(KIT, "ads", "fonts", "Inter-Bold.otf")
    return ImageFont.truetype(inter, size) if os.path.exists(inter) else ImageFont.load_default()


# ---------- files ----------

def car_dir(slug):
    d = os.path.join(CAROUSELS, slug)
    if not os.path.isdir(d):
        sys.exit(f"no carousel called {slug} in {CAROUSELS}")
    return d


def load(slug):
    d = car_dir(slug)
    return d, json.load(open(os.path.join(d, "carousel.json")))


def wrap(draw, text, f, width):
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=f) <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def fit(draw, S, role, text, width, max_h, start, low, weight=None, lh=1.08):
    """the biggest size from start down to low at which text wraps into width x max_h"""
    size = start
    while True:
        f = font(S, role, size, weight)
        lines = wrap(draw, text, f, width)
        h = len(lines) * size * lh
        if h <= max_h or size <= low:
            return f, lines, size
        size -= 4


def cover_image(path, w, h):
    from PIL import Image, ImageOps
    im = Image.open(path).convert("RGB")
    return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.4))


def words(sl):
    n = 0
    for k in ("kicker", "title", "text", "stat", "caption", "by"):
        n += len(str(sl.get(k, "")).split())
    for it in sl.get("items", []):
        n += len(str(it).split())
    return n


# ---------- drawing ----------

def colours(S, ground):
    C = S["colors"]
    if ground == "dark":
        return rgba(C["dark"]), rgba(C["light"]), rgba(C.get("muted_dark", C["light"])), rgba(C["accent"])
    if ground == "accent":
        return rgba(C["accent"]), rgba(C["ink"]), rgba(C["ink"], 170), rgba(C["ink"])
    if ground == "photo":
        return (0, 0, 0, 255), (255, 255, 255, 255), (255, 255, 255, 200), rgba(C["accent"])
    return rgba(C["light"]), rgba(C["ink"]), rgba(C.get("muted_light", C["ink"])), rgba(C.get("accent_on_light", C["accent"]))


def draw_lines(draw, xy, lines, f, size, fill, align, width, lh=1.08):
    x, y = xy
    for ln in lines:
        lx = x + (width - draw.textlength(ln, font=f)) / 2 if align == "center" else x
        draw.text((lx, y), ln, font=f, fill=fill)
        y += size * lh
    return y


def mark(draw, kind, i, x, y, s, col, S, ink):
    if kind == "number":
        f = font(S, "mono", int(s * 0.9))
        draw.text((x, y), f"{i:02d}", font=f, fill=col)
    elif kind == "check":
        draw.line([(x, y + s * .55), (x + s * .38, y + s * .9), (x + s, y + s * .15)], fill=col, width=max(4, s // 8))
    elif kind == "x":
        w = max(4, s // 8)
        draw.line([(x, y + s * .1), (x + s * .8, y + s * .9)], fill=col, width=w)
        draw.line([(x + s * .8, y + s * .1), (x, y + s * .9)], fill=col, width=w)
    else:
        draw.ellipse([x + s * .25, y + s * .35, x + s * .55, y + s * .65], fill=col)


def render_slide(S, C, d, sl, n, total):
    from PIL import Image, ImageDraw, ImageFilter
    W, H = SIZES.get(C.get("size", "4:5"), SIZES["4:5"])
    lay = sl.get("layout", "text")
    ground = sl.get("ground") or ("photo" if lay in ("photo",) or (lay == "cover" and sl.get("image")) else "light")
    bg, ink, muted, acc = colours(S, ground)
    img = Image.new("RGBA", (W, H), bg)
    align = sl.get("align", "center" if lay in ("stat", "quote", "cta") else "left")
    tw = W - 2 * M
    title_role = "display"

    def photo_ground():
        if sl.get("image"):
            img.paste(cover_image(os.path.join(d, sl["image"]), W, H), (0, 0))
            shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shade)
            for yy in range(H):            # a soft dark gradient under the words
                a = int(max(0, (yy / H - 0.35)) / 0.65 * 190)
                sd.line([(0, yy), (W, yy)], fill=(0, 0, 0, a))
            img.alpha_composite(shade)

    draw = ImageDraw.Draw(img)
    if ground == "photo" and lay != "photos3":
        photo_ground()
        draw = ImageDraw.Draw(img)

    top, bottom = 120, H - 150
    if lay == "photos3":
        ims = sl.get("images", [])[:3]
        gap, ph = 12, int(H * 0.42)
        pw = (W - 2 * gap) // 3
        for i, p in enumerate(ims):
            img.paste(cover_image(os.path.join(d, p), pw, ph), (i * (pw + gap), 0))
        top = ph + 70
    elif lay == "split" and sl.get("image"):
        ph = int(H * 0.5)
        img.paste(cover_image(os.path.join(d, sl["image"]), W, ph), (0, 0))
        top = ph + 60
    elif lay == "notes":
        draw.rounded_rectangle([M - 30, 90, W - M + 30, H - 120], 36, fill=(255, 255, 255, 255))
        nf = font(S, "text", 30, 600)
        draw.text((M + 6, 120), "< Notes", font=nf, fill=(214, 160, 0, 255))
        ink, muted = (20, 20, 20, 255), (120, 120, 120, 255)
        top = 210

    y = top
    if lay in ("text", "list") and ground != "photo":
        y = top = int(H * 0.2)
    if sl.get("kicker") and not (lay == "cover" and ground == "photo"):
        kf = font(S, "mono", 30)
        y = draw_lines(draw, (M, y), [sl["kicker"].upper()], kf, 30, muted if ground != "photo" else (255, 255, 255, 220),
                       align, tw) + 22

    if lay == "stat":
        sf, sl_lines, ss = fit(draw, S, "display", sl.get("stat", ""), tw, H * 0.38, 330, 120)
        y = max(y, H * 0.22)
        y = draw_lines(draw, (M, y), sl_lines, sf, ss, acc, align, tw, 1.0) + 30
        if sl.get("text"):
            tf, tl, ts = fit(draw, S, "text", sl["text"], tw, H * 0.3, 54, 34)
            draw_lines(draw, (M, y), tl, tf, ts, ink, align, tw, 1.3)
    elif lay == "quote":
        qf = font(S, "display", 200)
        draw.text((M if align == "left" else W / 2 - 50, y - 20), "“", font=qf, fill=acc)
        y += 150
        tf, tl, ts = fit(draw, S, "display", sl.get("text", ""), tw, H * 0.45, 76, 40, lh=1.15)
        y = draw_lines(draw, (M, y), tl, tf, ts, ink, align, tw, 1.15) + 30
        if sl.get("by"):
            draw_lines(draw, (M, y), ["— " + sl["by"] if False else sl["by"]], font(S, "mono", 30), 30, muted, align, tw)
    elif lay == "photo":
        if sl.get("caption"):
            cf, cl, cs = fit(draw, S, "text", sl["caption"], tw - 60, H * 0.25, 50, 34)
            bh = len(cl) * cs * 1.25 + 50
            by = H - 170 - bh
            draw.rounded_rectangle([M, by, W - M, by + bh], 18, fill=rgba(S["colors"]["textbox_bg"]))
            draw_lines(draw, (M + 30, by + 25), cl, cf, cs, rgba(S["colors"]["textbox_ink"]), "left", tw - 60, 1.25)
    else:
        if lay == "cover" and ground == "photo":
            # cover on a photo: the title sits low, over the gradient
            tf, tl, ts = fit(draw, S, title_role, sl.get("title", ""), tw, H * 0.4, 120, 56)
            y = H - 190 - len(tl) * ts * 1.05
            if sl.get("kicker"):
                draw_lines(draw, (M, y - 60), [sl["kicker"].upper()], font(S, "mono", 30), 30, (255, 255, 255, 220), align, tw)
            y = draw_lines(draw, (M, y), tl, tf, ts, ink, align, tw, 1.05)
        elif sl.get("title"):
            big = {"cover": (130, H * 0.5), "cta": (96, H * 0.35), "photos3": (88, H * 0.3)}.get(lay, (78, H * 0.28))
            if lay == "cover":
                y = max(y, H * 0.25)
            if lay == "cta":
                y = max(y, H * 0.28)
            tf, tl, ts = fit(draw, S, title_role, sl["title"], tw, big[1], big[0], 44)
            y = draw_lines(draw, (M, y), tl, tf, ts, ink, align, tw, 1.06) + 34
        if lay in ("list", "notes") and sl.get("items"):
            items = sl["items"]
            room = bottom - y
            size = 50
            while size > 30:
                f = font(S, "text", size)
                h = sum(len(wrap(draw, it, f, tw - size * 1.6)) * size * 1.25 + size * 0.7 for it in items)
                if h <= room:
                    break
                size -= 2
            f = font(S, "text", size)
            kind = sl.get("mark", "dot" if lay == "notes" else "number")
            for i, it in enumerate(items, 1):
                mark(draw, kind, i, M, y + size * 0.05, size, acc if lay != "notes" else (40, 40, 40, 255), S, ink)
                y = draw_lines(draw, (M + size * 1.6, y), wrap(draw, it, f, tw - size * 1.6), f, size, ink, "left",
                               tw, 1.25) + size * 0.7
        if sl.get("text") and lay not in ("stat", "quote"):
            room = bottom - y
            tf, tl, ts = fit(draw, S, "text", sl["text"], tw, room, 50, 32, lh=1.35)
            y = draw_lines(draw, (M, y), tl, tf, ts, ink if lay != "cover" else muted, align, tw, 1.35)

    # footer: handle, page number, a swipe cue on the cover
    ff = font(S, "mono", 28)
    fcol = muted if ground != "photo" else (255, 255, 255, 210)
    if lay == "notes":
        fcol = muted
    if C.get("handle"):
        draw.text((M, H - 92), C["handle"], font=ff, fill=fcol)
    if C.get("numbers", True) and total > 1:
        t = f"{n}/{total}"
        draw.text((W - M - draw.textlength(t, font=ff), H - 92), t, font=ff, fill=fcol)
    if n == 1 and total > 1 and lay != "photo":
        t = "swipe →"
        draw.text((W - M - draw.textlength(t, font=ff), H - 140), t, font=ff, fill=fcol)
    return img


# ---------- commands ----------

STARTER = {
    "size": "4:5",
    "style": "",
    "handle": "",
    "numbers": True,
    "slides": [
        {"layout": "cover", "ground": "light", "kicker": "TOPIC", "title": "The promise of the post, in one line"},
        {"layout": "text", "ground": "light", "title": "The problem", "text": "Two or three short sentences."},
        {"layout": "list", "ground": "dark", "title": "What to check", "items": ["First", "Second", "Third"], "mark": "number"},
        {"layout": "stat", "ground": "accent", "stat": "9/10", "text": "One line that makes the number land."},
        {"layout": "cta", "ground": "dark", "title": "Save this for later", "text": "Comment WORD and I'll send you the guide."},
    ],
}


def cmd_new(slug, *args):
    a = list(args)
    size = "4:5"
    if "--size" in a:
        i = a.index("--size")
        size = a[i + 1]
        del a[i:i + 2]
    d = os.path.join(CAROUSELS, slug)
    if os.path.exists(os.path.join(d, "carousel.json")):
        sys.exit(f"{d}/carousel.json already exists")
    os.makedirs(os.path.join(d, "assets"), exist_ok=True)
    C = json.loads(json.dumps(STARTER))
    C["size"] = size if size in SIZES else "4:5"
    S = pack()
    C["handle"] = S.get("creator", {}).get("handle", "") or ""
    photos = []
    for p in a:
        p = os.path.expanduser(p)
        if not os.path.exists(p):
            sys.exit(f"no file {p}")
        dst = os.path.join("assets", os.path.basename(p))
        shutil.copy(p, os.path.join(d, dst))
        photos.append(dst)
    if photos:
        C["slides"][0].update(ground="photo", image=photos[0])
        if len(photos) >= 3:
            C["slides"].insert(1, {"layout": "photos3", "images": photos[:3], "title": "Three photos, one line"})
    json.dump(C, open(os.path.join(d, "carousel.json"), "w"), indent=2)
    print(f"NEW {d}/carousel.json  ({len(C['slides'])} slides, {C['size']})")


def problems(d, C):
    p = []
    sl = C.get("slides", [])
    if not sl:
        p.append("no slides")
    if len(sl) > MAX_SLIDES:
        p.append(f"{len(sl)} slides: Instagram takes {MAX_SLIDES} at most")
    if C.get("size", "4:5") not in SIZES:
        p.append(f"size {C.get('size')}: use 4:5, 1:1 or 9:16")
    for i, s in enumerate(sl, 1):
        lay = s.get("layout", "text")
        if lay not in LAYOUTS:
            p.append(f"slide {i}: layout {lay} is not one of {', '.join(sorted(LAYOUTS))}")
        for k in ("image",):
            if s.get(k) and not os.path.exists(os.path.join(d, s[k])):
                p.append(f"slide {i}: no file {s[k]}")
        for im in s.get("images", []):
            if not os.path.exists(os.path.join(d, im)):
                p.append(f"slide {i}: no file {im}")
        if lay == "photos3" and len(s.get("images", [])) != 3:
            p.append(f"slide {i}: photos3 needs exactly 3 images")
        if lay in ("photo", "split") and not s.get("image"):
            p.append(f"slide {i}: {lay} needs an image")
        if s.get("ground") == "photo" and not s.get("image"):
            p.append(f"slide {i}: a photo ground needs an image")
        if words(s) > WORDS_PER_SLIDE:
            p.append(f"slide {i}: {words(s)} words; keep a slide under {WORDS_PER_SLIDE} or split it")
        if lay == "stat" and not s.get("stat"):
            p.append(f"slide {i}: stat needs a stat")
    if sl and sl[0].get("layout") not in ("cover", "photos3", "photo", "stat", "quote"):
        p.append("slide 1 is the cover: give it a cover, photos3, photo, stat or quote layout")
    if sl and sl[-1].get("layout") != "cta":
        p.append("the last slide has no cta: say what to do (save, share, comment a word)")
    return p


def cmd_check(slug):
    d, C = load(slug)
    p = problems(d, C)
    for x in p:
        print("PROBLEM", x)
    print("CHECK OK" if not p else f"CHECK {len(p)} problem(s)")


def build(slug):
    d, C = load(slug)
    S = pack()
    total = len(C["slides"])
    return d, C, [render_slide(S, C, d, s, i, total) for i, s in enumerate(C["slides"], 1)]


def slide_text(s):
    t = []
    for k in ("kicker", "title", "stat", "text", "caption", "by"):
        if s.get(k):
            t.append(str(s[k]))
    t += ["- " + str(x) for x in s.get("items", [])]
    if s.get("image"):
        t.append(f"[photo: {s['image']}]")
    if s.get("images"):
        t.append("[photos: " + ", ".join(s["images"]) + "]")
    return t


def cmd_board(slug):
    d, C, imgs = build(slug)
    bd = os.path.join(d, "board")
    os.makedirs(bd, exist_ok=True)
    W, H = SIZES.get(C.get("size", "4:5"), SIZES["4:5"])
    rows = []
    for i, (im, s) in enumerate(zip(imgs, C["slides"]), 1):
        im.convert("RGB").resize((W // 2, H // 2)).save(os.path.join(bd, f"slide{i}.jpg"), quality=88)
        rows.append(f'<article class="scr"><img src="slide{i}.jpg" alt="slide {i}" style="aspect-ratio:{W}/{H}">'
                    f'<div class="meta"><b>Slide {i}</b><span>{html.escape(s.get("layout", "text"))}</span></div>'
                    f'<ul>{"".join(f"<li>{html.escape(t)}</li>" for t in slide_text(s))}</ul>'
                    f'<textarea data-i="{i}" placeholder="Note for slide {i}"></textarea></article>')
    probs = "".join(f"<li>{html.escape(x)}</li>" for x in problems(d, C)) or "<li class=ok>Every rule passes.</li>"
    page = open(os.path.join(KIT, "carousels", "board.html")).read()
    page = (page.replace("{{SLUG}}", html.escape(slug)).replace("{{ROWS}}", "".join(rows))
            .replace("{{PROBLEMS}}", probs).replace("{{N}}", str(len(imgs)))
            .replace("{{SIZE}}", html.escape(C.get("size", "4:5"))).replace("{{STYLE}}", html.escape(C.get("style") or "")))
    open(os.path.join(bd, "board.html"), "w").write(page)
    print(f"BOARD {bd}/board.html")


def cmd_render(slug):
    d, C, imgs = build(slug)
    out = os.path.join(d, "out")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith((".png", ".pdf")):
            os.remove(os.path.join(out, f))
    rgb = [im.convert("RGB") for im in imgs]
    for i, im in enumerate(rgb, 1):
        im.save(os.path.join(out, f"{i:02d}.png"))
    rgb[0].save(os.path.join(out, f"{slug}.pdf"), save_all=True, append_images=rgb[1:], resolution=144)
    print(f"RENDER {out}  ({len(rgb)} slides + {slug}.pdf)")


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("new", "check", "board", "render"):
        sys.exit(__doc__)
    {"new": cmd_new, "check": cmd_check, "board": cmd_board, "render": cmd_render}[a[0]](*a[1:])


if __name__ == "__main__":
    main()
