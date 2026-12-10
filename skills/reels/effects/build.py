#!/usr/bin/env python3
"""Effects picker: builds effects/index.html, one page with every effect the kit can put in a video.

Three shelves:
  - Effects: the kit's hand-built motion graphics (fx/LIBRARY.md, previews from fx/<name>/preview.jpg)
  - Data cards: full-screen cards for hi-fi (cards/LIBRARY.md, previews from cards/<name>/preview.jpg)
  - HyperFrames: the HyperFrames catalog (effects/hyperframes-catalog.json, Apache 2.0, previews hosted by HeyGen)
The creator taps effects to pick them; the page builds a line to paste into /fempreneur-reels:reels.
The creator's own saved effects (HOME/fx/LIBRARY.md) are added when present, so their library shows too.

The page wears the creator's own style (their pack's colours and fonts, HOME/style/), like the storyboard and the
cut editor. It is written into HOME (the kit folder is replaced on every update and is never written to).

Run: python3 effects/build.py [out.html]   (default: HOME/effects/index.html)
Open the result in a browser: it needs no server.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
HOME = os.path.expanduser(os.environ.get("FEMPRENEUR_REELS_HOME", "~/fempreneur-reels"))


def table(path):
    """rows of the first markdown table whose first cell is a `folder` name"""
    rows = []
    if not os.path.exists(path):
        return rows
    for line in open(path, encoding="utf-8"):
        if line.startswith("| `"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def plain(md):
    return re.sub(r"`([^`]*)`", r"\1", md).replace("**", "")


def rel(path, out_dir):
    """a link the page can load from anywhere: a file:// address (works across drives on Windows)"""
    import pathlib
    return pathlib.Path(path).resolve().as_uri()


def kit_fx(lib, root, out_dir, shelf):
    items = []
    for c in table(lib):
        names = re.findall(r"`([^`]+)`", c[0])
        if not names:
            continue
        name = names[0]
        prev = os.path.join(root, name, "preview.jpg")
        items.append(dict(id=name, pick=name, shelf=shelf, title=name.replace("-", " ").capitalize(),
                          tagline=plain(c[2]) if len(c) > 2 else "", when=plain(c[3]) if len(c) > 3 else "",
                          group=plain(c[1]) if len(c) > 1 else "", also=names[1:],
                          poster=rel(prev, out_dir) if os.path.exists(prev) else None, video=None, vertical=True))
    return items


def cards(out_dir):
    items = []
    for c in table(os.path.join(KIT, "cards", "LIBRARY.md")):
        name = re.findall(r"`([^`]+)`", c[0])[0]
        prev = os.path.join(KIT, "cards", name, "preview.jpg")
        items.append(dict(id=name, pick=f"card:{name}", shelf="cards", title=name.replace("-", " ").capitalize(),
                          tagline=plain(c[2]), when=plain(c[3]), group=f"{plain(c[1])} card",
                          poster=rel(prev, out_dir) if os.path.exists(prev) else None, video=None, vertical=True))
    return items


def hyperframes():
    cat = json.load(open(os.path.join(HERE, "hyperframes-catalog.json")))
    labels = {g["id"]: g["label"] for g in cat["groups"]}
    items = []
    for i in cat["items"]:
        w, h = i.get("width"), i.get("height")
        items.append(dict(id=i["id"], pick=f"hf:{i['id']}", shelf="hf", title=i["title"], tagline=i.get("tagline") or "",
                          when="", group=labels.get(i.get("group"), i.get("group") or ""), kind=i.get("kind"),
                          poster=i.get("poster"), video=i.get("video"),
                          vertical=bool(w and h and h > w), size=f"{w}x{h}" if w and h else "",
                          tags=i.get("tags") or []))
    return items, cat


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HOME, "effects", "index.html")
    out_dir = os.path.dirname(out)
    os.makedirs(out_dir, exist_ok=True)
    items = kit_fx(os.path.join(KIT, "fx", "LIBRARY.md"), os.path.join(KIT, "fx"), out_dir, "fx")
    mine = kit_fx(os.path.join(HOME, "fx", "LIBRARY.md"), os.path.join(HOME, "fx"), out_dir, "mine")
    hf, cat = hyperframes()
    data = mine + items + cards(out_dir) + hf
    page = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    page = page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    page = page.replace("{{HF_REV}}", html.escape(cat["revision"][:7]))
    theme, who = "", "Fempreneur Reels"
    if os.path.exists(os.path.join(HOME, "style", "style.json")):
        try:
            sys.path.insert(0, os.path.join(KIT, "pipeline"))
            import storyboard as SB
            import style as ST
            S = ST.load(os.path.join(HOME, "style", "style.json"))
            theme = SB.theme_css(S, out_dir)
            who = (S.get("creator") or {}).get("name") or who
        except Exception as e:                                  # the page still works in its own neutral look
            print(f"(neutral look: {e})")
    page = page.replace("/*__THEME__*/", theme).replace("{{WHO}}", html.escape(str(who)))
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"{out}  ({len(mine)} yours, {len(items)} effects, {len(data) - len(mine) - len(items) - len(hf)} cards, {len(hf)} HyperFrames)")


if __name__ == "__main__":
    main()
