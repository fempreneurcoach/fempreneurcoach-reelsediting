#!/usr/bin/env python3
"""Builds guide/index.html: the tabbed guide for creators (setup, commands, start to finish, styles, effects,
HyperFrames, B-roll Ads). Data comes from the kit itself, so the guide never drifts from the plugin:
  - effects and data cards: skills/reels/fx/LIBRARY.md, skills/reels/cards/LIBRARY.md (previews in guide/img/)
  - HyperFrames: skills/reels/effects/hyperframes-catalog.json
  - styles: guide/styles.json (the same names as skills/reels/modes/STYLES.md)
Run: python3 guide/build.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.path.dirname(HERE), "skills", "reels")


def table(path):
    return [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in open(path, encoding="utf-8") if line.startswith("| `")]


def plain(md):
    return re.sub(r"`([^`]*)`", r"\1", md).replace("**", "")


def short(t, n=180):
    t = plain(t)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "..."


def js(x):
    return json.dumps(x, ensure_ascii=False).replace("</", "<\\/")


def main():
    fx = []
    for c in table(os.path.join(KIT, "fx", "LIBRARY.md")):
        name = re.findall(r"`([^`]+)`", c[0])[0]
        fx.append(dict(id=name, pick=name, shelf="Effects", title=name.replace("-", " ").capitalize(),
                       layer=plain(c[1]), what=short(c[2]), when=short(c[3], 120), img=f"img/fx/{name}.jpg"))
    for c in table(os.path.join(KIT, "cards", "LIBRARY.md")):
        name = re.findall(r"`([^`]+)`", c[0])[0]
        fx.append(dict(id=name, pick=f"card:{name}", shelf="Data cards", title=name.replace("-", " ").capitalize(),
                       layer=f"{plain(c[1])} card", what=short(c[2]), when=short(c[3], 120),
                       img=f"img/cards/{name}.jpg"))
    cat = json.load(open(os.path.join(KIT, "effects", "hyperframes-catalog.json")))
    hf = [dict(id=i["id"], t=i["title"], d=i.get("tagline") or "", g=i.get("group") or "", k=i.get("kind"),
               u=i.get("video") or "", tags=" ".join(i.get("tags") or []),
               v=bool(i.get("width") and i.get("height") and i["height"] > i["width"])) for i in cat["items"]]
    groups = {g["id"]: g["label"] for g in cat["groups"]}
    st = json.load(open(os.path.join(HERE, "styles.json")))["styles"]
    ads = "".join(f'<img src="img/steps/ad-screen{i}.jpg" alt="B-roll ad screen {i}">' for i in (1, 2, 4, 5))
    page = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    page = (page.replace("{{FX}}", js(fx)).replace("{{HF}}", js(hf)).replace("{{ST}}", js(st))
            .replace("{{HFG}}", js(groups)).replace("{{AD_IMGS}}", ads))
    open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(page)
    print(f"GUIDE {os.path.join(HERE, 'index.html')}  ({len(fx)} effects, {len(hf)} HyperFrames, {len(st)} styles)")


if __name__ == "__main__":
    main()
