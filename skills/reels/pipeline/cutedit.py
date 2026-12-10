#!/usr/bin/env python3
"""Cut editor: the creator previews the cut and changes it themselves before anything renders.

A page on this computer plays the cut as it stands (framed 9:16, the way the video will look), shows every word of
the take with the kept words lit and the cut ones struck through, and lists the clips in playing order. The creator
clicks or drags across words to cut or restore them, nudges any clip's in and out points, plays one clip alone,
moves a clip earlier or later (a hook pulled to the front), deletes one, undoes, and saves. Saving rewrites KEEP
in edit.py (the old one is kept in work/cutedit/keep-history.json) and prints CUT SAVED.

  PY pipeline/cutedit.py prepare <project>     a light preview copy of the footage + every word of it, once
  PY pipeline/cutedit.py serve <project> [--port 8766]
                                              the editor at http://127.0.0.1:8766 (Ctrl+C to stop)
  PY pipeline/cutedit.py map <project> <t> [<t> ...]
                                              output times on the cut before the last save -> times on the new
                                              cut ("cut" when that moment is no longer in the video)

After CUT SAVED: run cut.py --plan and cut.py, words.py again, then move every timed entry in edit.py (captions,
hook, boxes, overlays, cards, fx, sound) with `map`, and drop or re-place any that come back "cut".
"""
import ast
import datetime
import http.server
import json
import os
import subprocess
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_edit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
MARGIN = 30.0         # a pulled project shows this much of the long video around its pick, not all of it


def work(project):
    d = os.path.join(project, "work", "cutedit")
    os.makedirs(d, exist_ok=True)
    return d


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


def window(project, E):
    """the stretch of the source the editor works on: all of it, or the area around a pulled moment"""
    total = duration(E.SRC)
    pulled = os.path.join(project, "pulled-from.json")
    if os.path.exists(pulled) and E.KEEP:
        lo = min(a for a, _ in E.KEEP)
        hi = max(b for _, b in E.KEEP)
        return max(0.0, lo - MARGIN), min(total, hi + MARGIN)
    return 0.0, total


def source_words(project, E, w0, w1):
    """[[start, end, word], ...] in source seconds for the window: from a pull's transcript when there is one,
    else transcribed once here"""
    d = work(project)
    pulled = os.path.join(project, "pulled-from.json")
    if os.path.exists(pulled):
        from common import HOME
        p = json.load(open(pulled))
        cache = os.path.join(HOME, "pulls", p.get("pull", ""), "work", "words-v2.json")
        if os.path.exists(cache):
            words = [w for piece in json.load(open(cache)).values() for w in piece]
            return sorted((w for w in words if w[0] >= w0 and w[1] <= w1), key=lambda w: w[0])
    import pull
    return [w for w in pull.transcribe(E.SRC, d) if w[0] >= w0 and w[1] <= w1]


def prepare(project):
    E = load_edit(project)
    d = work(project)
    w0, w1 = window(project, E)
    proxy = os.path.join(d, "proxy.mp4")
    if os.environ.get("FEMPRENEUR_REELS_PROXY") == "webm":            # for test browsers without H.264 only
        proxy = os.path.join(d, "proxy.webm")
        if not os.path.exists(proxy):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{w0:.3f}", "-to", f"{w1:.3f}", "-i", E.SRC,
                            "-vf", "scale=-2:360", "-c:v", "libvpx-vp9", "-b:v", "600k", "-deadline", "realtime",
                            "-cpu-used", "8", "-g", "15", "-c:a", "libopus", proxy], check=True)
    if not os.path.exists(proxy):
        print("making a light preview copy of the footage ...", flush=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{w0:.3f}", "-to", f"{w1:.3f}", "-i", E.SRC,
                        "-vf", "scale=-2:'min(720,ih)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
                        "-g", "15", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", proxy], check=True)
    words = source_words(project, E, w0, w1)
    json.dump(dict(w0=w0, w1=w1, words=words), open(os.path.join(d, "words.json"), "w"))
    print(f"ready: {len(words)} words, {w1 - w0:.0f}s of footage -> {d}")


def keep_lines(src):
    """(first line, last line) of the KEEP = [...] assignment in edit.py, 1-based"""
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "KEEP" for t in node.targets):
            return node.lineno, node.end_lineno
    return None


def write_keep(project, keep):
    path = os.path.join(project, "edit.py")
    src = open(path).read()
    span = keep_lines(src)
    if not span:
        sys.exit("edit.py has no KEEP = [...] line")
    lines = src.split("\n")
    body = ",\n        ".join(f"({a:.3f}, {b:.3f})" for a, b in keep)
    new = f"KEEP = [{body}]      # saved from the cut editor {datetime.datetime.now():%Y-%m-%d %H:%M}"
    lines[span[0] - 1:span[1]] = new.split("\n")
    open(path, "w").write("\n".join(lines))


def plan_of(keep):
    """[(source start, source end, output start)] for a KEEP list"""
    out, t = [], 0.0
    for a, b in keep:
        out.append((a, b, t))
        t += b - a
    return out


def to_source(keep, t):
    for a, b, o in plan_of(keep):
        if o - 1e-6 <= t <= o + (b - a) + 1e-6:
            return a + (t - o)
    return None


def to_output(keep, s):
    for a, b, o in plan_of(keep):
        if a - 1e-6 <= s <= b + 1e-6:
            return o + (s - a)
    return None


def map_times(project, times):
    hist = os.path.join(work(project), "keep-history.json")
    if not os.path.exists(hist):
        sys.exit("no saved cut yet: nothing to map")
    h = json.load(open(hist))
    old, new = h[-1]["before"], h[-1]["after"]
    for t in times:
        s = to_source(old, t)
        n = to_output(new, s) if s is not None else None
        print(f"{t:.3f} -> {'cut' if n is None else f'{n:.3f}'}")


def page(project, E):
    """the editor page, in the creator's fonts and colours when the project has their pack"""
    d = work(project)
    html = open(os.path.join(KIT, "storyboard", "cutedit.html"), encoding="utf-8").read()
    theme = ""
    try:
        import storyboard as SB
        import style as ST
        theme = SB.theme_css(ST.load(os.path.join(project, "style", "style.json")), d)
    except Exception as e:                                          # the editor still works in its own neutral look
        print(f"(using the neutral look: {e})", flush=True)
    html = html.replace("/*__THEME__*/", theme).replace("__TITLE__", str(E.TITLE))
    if os.environ.get("FEMPRENEUR_REELS_PROXY") == "webm":
        html = html.replace('src="proxy.mp4"', 'src="proxy.webm"')
    return html


def serve(project, port):
    E = load_edit(project)
    d = work(project)
    if not os.path.exists(os.path.join(d, "proxy.mp4")) or not os.path.exists(os.path.join(d, "words.json")):
        prepare(project)
    lock = threading.Lock()
    index = page(project, E).encode()

    def state():
        e = load_edit(project)
        W = json.load(open(os.path.join(d, "words.json")))
        fw, fh, fx, fy = e.FRAMES.get("WIDE", list(e.FRAMES.values())[0])
        sw, sh = (int(x) for x in subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
             e.SRC], capture_output=True, text=True).stdout.strip().split(",")[:2])
        notes_path = os.path.join(d, "notes.json")
        return dict(title=e.TITLE, keep=[list(k) for k in e.KEEP], w0=W["w0"], w1=W["w1"], words=W["words"],
                    crop=dict(x=fx / sw, y=fy / sh, w=fw / sw, h=fh / sh),
                    notes=json.load(open(notes_path)) if os.path.exists(notes_path) else [])

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=d, **kw)

        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = self.path.split("?")[0]
            if p in ("/", "/index.html"):
                return self._send(200, index, "text/html; charset=utf-8")
            if p == "/api/state":
                return self._send(200, json.dumps(state()).encode(), "application/json")
            return self.media(p)

        def media(self, p):
            """files from the work folder, with byte ranges: browsers seek video by asking for pieces of it"""
            path = os.path.realpath(os.path.join(d, p.lstrip("/")))
            if not path.startswith(os.path.realpath(d) + os.sep) or not os.path.isfile(path):
                return self._send(404, b"not found", "text/plain")
            size = os.path.getsize(path)
            ctype = self.guess_type(path)
            rng = self.headers.get("Range", "")
            start, end = 0, size - 1
            if rng.startswith("bytes="):
                a, _, b = rng[6:].split(",")[0].partition("-")
                try:
                    if a:
                        start, end = int(a), (int(b) if b else size - 1)
                    else:
                        start, end = size - int(b), size - 1
                except ValueError:
                    pass
                end = min(end, size - 1)
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
            try:
                with open(path, "rb") as fh:
                    fh.seek(start)
                    self.send_response(206 if rng else 200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Length", str(end - start + 1))
                    if rng:
                        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                    self.end_headers()
                    left = end - start + 1
                    while left > 0:
                        chunk = fh.read(min(left, 1 << 16))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass                                          # the browser moved on to another piece: normal when seeking

        def do_POST(self):
            p = self.path.split("?")[0]
            try:
                body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 1 << 20)))
            except ValueError:
                return self._send(400, b'{"error":"bad json"}', "application/json")
            if p == "/api/save":
                try:
                    keep = [(round(float(a), 3), round(float(b), 3)) for a, b in body["keep"]]
                except (KeyError, TypeError, ValueError):
                    return self._send(400, b'{"error":"send {keep: [[start, end], ...]}"}', "application/json")
                keep = [(a, b) for a, b in keep if b - a >= 0.1]
                if not keep:
                    return self._send(400, b'{"error":"the cut is empty"}', "application/json")
                with lock:
                    before = [list(k) for k in load_edit(project).KEEP]
                    write_keep(project, keep)
                    hist = os.path.join(d, "keep-history.json")
                    h = json.load(open(hist)) if os.path.exists(hist) else []
                    h.append(dict(at=datetime.datetime.now().isoformat(timespec="seconds"), before=before,
                                  after=[list(k) for k in keep]))
                    json.dump(h, open(hist, "w"), indent=1)
                length = sum(b - a for a, b in keep)
                print(f"CUT SAVED: {len(keep)} clips, {length:.1f}s. KEEP in edit.py is updated.", flush=True)
                return self._send(200, json.dumps(dict(ok=True, length=length)).encode(), "application/json")
            if p == "/api/notes":
                text = str(body.get("text", "")).strip()[:4000]
                if not text:
                    return self._send(400, b'{"error":"empty note"}', "application/json")
                with lock:
                    path = os.path.join(d, "notes.json")
                    notes = json.load(open(path)) if os.path.exists(path) else []
                    notes.append(dict(at=datetime.datetime.now().isoformat(timespec="seconds"),
                                      clip=body.get("clip"), time=body.get("time"), text=text))
                    json.dump(notes, open(path, "w"), indent=1)
                print(f"NOTE ({body.get('clip') or 'whole cut'}): {text}", flush=True)
                return self._send(200, b'{"ok":true}', "application/json")
            return self._send(404, b'{"error":"not found"}', "application/json")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Cut editor: http://127.0.0.1:{port}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("prepare", "serve", "map"):
        sys.exit(__doc__)
    project = os.path.abspath(os.path.expanduser(a[1]))
    if not os.path.exists(os.path.join(project, "edit.py")):
        sys.exit(f"not a project: {project}")
    if a[0] == "prepare":
        prepare(project)
    elif a[0] == "serve":
        serve(project, int(a[a.index("--port") + 1]) if "--port" in a else 8766)
    else:
        map_times(project, [float(x) for x in a[2:]])


if __name__ == "__main__":
    main()
