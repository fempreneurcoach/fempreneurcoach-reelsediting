#!/usr/bin/env python3
"""Builds guide/index.html: the tabbed guide for creators (setup, commands, start to finish, styles, effects,
HyperFrames, B-roll Ads). Data comes from the kit itself, so the guide never drifts from the plugin:
  - effects and data cards: skills/reels/fx/LIBRARY.md, skills/reels/cards/LIBRARY.md (previews in guide/img/)
  - HyperFrames: skills/reels/effects/hyperframes-catalog.json
  - styles: guide/styles.json (the same names as skills/reels/modes/STYLES.md)
Run: python3 guide/build.py
"""
import sys, json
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
    pub = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--public" else None
    def vid(rel):
        return rel if os.path.exists(os.path.join(HERE, rel)) else ""
    fx = []
    for c in table(os.path.join(KIT, "fx", "LIBRARY.md")):
        name = re.findall(r"`([^`]+)`", c[0])[0]
        fx.append(dict(id=name, pick=name, shelf="Effects", title=name.replace("-", " ").capitalize(),
                       layer=plain(c[1]), what=short(c[2]), when=short(c[3], 120), img=f"img/fx/{name}.jpg", vid=vid(f"img/fx/{name}.mp4")))
    for c in table(os.path.join(KIT, "cards", "LIBRARY.md")):
        name = re.findall(r"`([^`]+)`", c[0])[0]
        fx.append(dict(id=name, pick=f"card:{name}", shelf="Data cards", title=name.replace("-", " ").capitalize(),
                       layer=f"{plain(c[1])} card", what=short(c[2]), when=short(c[3], 120),
                       img=f"img/cards/{name}.jpg", vid=vid(f"img/cards/{name}.mp4")))
    cat = json.load(open(os.path.join(KIT, "effects", "hyperframes-catalog.json")))
    hf = [dict(id=i["id"], t=i["title"], d=i.get("tagline") or "", g=i.get("group") or "", k=i.get("kind"),
               u=i.get("video") or "", tags=" ".join(i.get("tags") or []),
               v=bool(i.get("width") and i.get("height") and i["height"] > i["width"])) for i in cat["items"]]
    groups = {g["id"]: g["label"] for g in cat["groups"]}
    st = json.load(open(os.path.join(HERE, "styles.json")))["styles"]
    # real client frames live only in the private, git-ignored real.json and img/real/ (never in the public repo)
    # inspo thumbnails and creator handles: private, git-ignored inspo.json and img/inspo/ (shown with a link back)
    ip = os.path.join(HERE, "inspo.json")
    insp = json.load(open(ip)) if os.path.exists(ip) else {}
    for s in st:
        for e in s.get("examples", []):
            m = re.search(r"/(?:reels?|p)/([^/]+)", e["url"])
            i = insp.get(m.group(1)) if m else None
            if i and pub:
                e["handle"] = i["handle"]
            elif i and os.path.exists(os.path.join(HERE, i["img"])):
                e["img"], e["handle"] = i["img"], i["handle"]
                e["frames"] = [f"img/inspo/frames/{m.group(1)}-{k}.jpg" for k in range(1, 7)
                               if os.path.exists(os.path.join(HERE, f"img/inspo/frames/{m.group(1)}-{k}.jpg"))]
    rp = os.path.join(HERE, "real.json")
    real = json.load(open(rp)) if os.path.exists(rp) and not pub else {}
    for s in st:
        s["real"] = [r for r in real.get(s["id"], []) if os.path.exists(os.path.join(HERE, r["src"]))]
    ads = "".join(f'<img src="img/steps/ad-screen{i}.jpg" alt="B-roll ad screen {i}">' for i in (1, 2, 4, 5))
    page = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    def step(m):
        name = m.group(1)
        for rel in ((f"img/steps/{name}.jpg",) if pub else (f"img/real/steps/{name}.jpg", f"img/steps/{name}.jpg")):
            if os.path.exists(os.path.join(HERE, rel)):
                return rel
        return "img/standin.jpg"
    page = re.sub(r"\{\{STEP:([a-z-]+)\}\}", step, page)
    page = (page.replace("{{FX}}", js(fx)).replace("{{HF}}", js(hf)).replace("{{ST}}", js(st))
            .replace("{{HFG}}", js(groups)).replace("{{AD_IMGS}}", ads))
    if pub:
        # public landing page: no client photos, no creators' frames (inspo stays a credited link)
        import shutil
        shutil.rmtree(pub, ignore_errors=True); os.makedirs(os.path.join(pub, "img"))
        for d in ("cards", "fx", "steps"):
            shutil.copytree(os.path.join(HERE, "img", d), os.path.join(pub, "img", d))
        shutil.copy(os.path.join(HERE, "img", "standin.jpg"), os.path.join(pub, "img"))
        open(os.path.join(pub, ".nojekyll"), "w").close()
        assert "img/real/" not in page and "img/inspo/" not in page
    out = os.path.join(pub or HERE, "index.html")
    open(out, "w", encoding="utf-8").write(page)
    print(f"GUIDE {out}  ({len(fx)} effects, {len(hf)} HyperFrames, {len(st)} styles)")


if __name__ == "__main__":
    main()
