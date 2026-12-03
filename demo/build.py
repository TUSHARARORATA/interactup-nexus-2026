"""InteractUp Nexus walkthrough video: real recordings of the live site + animated scenes, rendered frame by frame.

    demo/.venv/bin/python demo/capture.py            # 1. record the live site   -> demo/work/cap/
    demo/.venv/bin/python demo/tts.py                # 2. voice-over (Kokoro)    -> demo/work/voice/
    demo/.venv/bin/python demo/build.py 12.5 40      # 3a. preview frames at 12.5 s and 40 s -> demo/work/preview/
    demo/.venv/bin/python demo/build.py              # 3b. full render -> demo/out/interactup-nexus-demo.mp4

Each frame is drawn with Pillow and piped into ffmpeg. Music and sound effects are synthesised here too,
so the video has no third-party assets. (Pipeline reused from the Kavach AI demo video.)
"""
import json
import math
import re
import subprocess
import sys
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
WORK = HERE / "work"
CAP = WORK / "cap"
OUT = HERE / "out" / "interactup-nexus-demo.mp4"
URL = "interactup-nexus-798745001295.asia-south1.run.app"
REPO = "github.com/TUSHARARORATA/interactup-nexus-2026"

W, H, FPS = 1920, 1080, 30
BG = (11, 13, 18)
EMERALD = (255, 209, 102)
MINT = (255, 232, 170)
SAFFRON = (255, 140, 105)
RED = (248, 113, 113)
WHITE = (255, 255, 255)
GREY = (156, 163, 175)
DIM = (75, 85, 99)
CARD = (21, 25, 34)
HN = "/System/Library/Fonts/HelveticaNeue.ttc"
DEVANAGARI = "/System/Library/Fonts/Kohinoor.ttc"
WEIGHTS = {"regular": 0, "bold": 1, "light": 7, "medium": 10, "thin": 12}

DUR = json.loads((WORK / "durations.json").read_text())
LINES = json.loads((WORK / "lines.json").read_text())
PREVIEW = [float(x) for x in sys.argv[1:]]


# ---------------------------------------------------------------- drawing helpers
@lru_cache(None)
def font(size, weight="bold"):
    if weight == "deva":
        return ImageFont.truetype(DEVANAGARI, size, index=2)
    return ImageFont.truetype(HN, size, index=WEIGHTS[weight])


def ease(p):
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


def ease_back(p):
    p = min(max(p, 0.0), 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def prog(t, start, dur=0.6):
    return ease((t - start) / dur)


@lru_cache(None)
def text(txt, size, weight="bold", fill=WHITE, tracking=0):
    f = font(size, weight)
    asc, desc = f.getmetrics()
    width = int(sum(f.getlength(c) + tracking for c in txt) if tracking else f.getlength(txt)) + 8
    im = Image.new("RGBA", (max(width, 1), asc + desc + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if tracking:
        x = 2
        for c in txt:
            d.text((x, 0), c, font=f, fill=fill)
            x += f.getlength(c) + tracking
    else:
        d.text((2, 0), txt, font=f, fill=fill)
    return im


def wrap(txt, size, weight, maxw):
    f = font(size, weight)
    words, lines, cur = txt.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if f.getlength(trial) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


@lru_cache(None)
def para(txt, size, weight="bold", fill=WHITE, maxw=800, lh=1.18, center=False):
    lines = wrap(txt, size, weight, maxw)
    sprites = [text(ln, size, weight, fill) for ln in lines]
    step = int(size * lh)
    wmax = max(s.width for s in sprites)
    im = Image.new("RGBA", (wmax, step * (len(lines) - 1) + sprites[-1].height), (0, 0, 0, 0))
    for i, s in enumerate(sprites):
        im.alpha_composite(s, ((wmax - s.width) // 2 if center else 0, i * step))
    return im


def put(canvas, spr, x, y, a=1.0):
    if a <= 0.004 or spr is None:
        return
    x, y = int(round(x)), int(round(y))
    left, top = max(0, -x), max(0, -y)
    r, b = min(spr.width, W - x), min(spr.height, H - y)
    if r <= left or b <= top:
        return
    if (left, top, r, b) != (0, 0, spr.width, spr.height):
        spr = spr.crop((left, top, r, b))
    if a < 0.996:
        spr = spr.copy()
        spr.putalpha(spr.getchannel("A").point(lambda v, a=a: int(v * a)))
    canvas.alpha_composite(spr, (x + left, y + top))


class BlendDraw:
    """ImageDraw that alpha-blends onto an RGBA canvas (plain ImageDraw overwrites alpha)."""

    def __init__(self, canvas):
        self.c = canvas

    def _do(self, pts, pad, fn):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0 = int(math.floor(min(xs))) - pad, int(math.floor(min(ys))) - pad
        x1, y1 = int(math.ceil(max(xs))) + pad, int(math.ceil(max(ys))) + pad
        layer = Image.new("RGBA", (max(1, x1 - x0), max(1, y1 - y0)), (0, 0, 0, 0))
        fn(ImageDraw.Draw(layer), x0, y0)
        put(self.c, layer, x0, y0)

    def _box(self, name, box, **kw):
        a, b, c, d = box
        pad = kw.get("width", 1) + 2
        self._do([(a, b), (c, d)], pad, lambda dr, x0, y0: getattr(dr, name)((a - x0, b - y0, c - x0, d - y0), **kw))

    def rounded_rectangle(self, box, **kw):
        self._box("rounded_rectangle", box, **kw)

    def rectangle(self, box, **kw):
        self._box("rectangle", box, **kw)

    def ellipse(self, box, **kw):
        self._box("ellipse", box, **kw)

    def line(self, xy, **kw):
        pts = [(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]
        self._do(pts, kw.get("width", 1) + 2, lambda dr, x0, y0: dr.line([(p[0] - x0, p[1] - y0) for p in pts], **kw))

    def polygon(self, pts, **kw):
        self._do(pts, kw.get("width", 1) + 2, lambda dr, x0, y0: dr.polygon([(p[0] - x0, p[1] - y0) for p in pts], **kw))


def rise(canvas, spr, x, y, t, start, dur=0.6, dist=36, a_mul=1.0):
    p = prog(t, start, dur)
    put(canvas, spr, x, y + (1 - p) * dist, p * a_mul)


def radial_glow(size, color, peak):
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    a = (peak * np.exp(-d * d * 3.2)).clip(0, 255).astype(np.uint8)
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3] = color[0], color[1], color[2], a
    return Image.fromarray(arr, "RGBA")


GLOW = radial_glow(1300, EMERALD, 46)
GLOW_SAFFRON = radial_glow(1000, SAFFRON, 30)


@lru_cache(None)
def base(kind):
    im = Image.new("RGBA", (W, H), BG + (255,))
    if kind == "right":
        im.alpha_composite(GLOW, (W - 1060, -160))
    elif kind == "center":
        im.alpha_composite(GLOW, ((W - 1300) // 2, (H - 1300) // 2 + 60))
    elif kind == "left":
        im.alpha_composite(GLOW, (-560, -240))
        im.alpha_composite(GLOW_SAFFRON, (W - 700, H - 600))
    elif kind == "intro":
        im.alpha_composite(GLOW, (W - 1180, -160))
        im.alpha_composite(GLOW_SAFFRON, (-400, H - 520))
    return im


# ---------------------------------------------------------------- logo (drawn here: a yellow tile with an up arrow)
@lru_cache(None)
def logo(size, tick=True):
    s = size / 512
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=int(110 * s), fill=EMERALD + (255,))
    ink = (11, 13, 18, 255)
    d.polygon([(x * s, y * s) for x, y in [(256, 112), (396, 262), (310, 262), (310, 400), (202, 400), (202, 262), (116, 262)]], fill=ink)
    return im


# ---------------------------------------------------------------- recorded clips
class Clip:
    def __init__(self, name):
        d = json.loads((CAP / name / "index.json").read_text())
        self.dir = CAP / name
        self.ts = [f[0] for f in d["frames"]]
        self.files = [f[1] for f in d["frames"]]
        self.m = d["markers"]
        self.size = Image.open(self.dir / self.files[0]).size

    def t(self, marker, off=0.0):
        return self.m[marker] + off

    def frame(self, abs_t, w, h):
        i = max(0, bisect_right(self.ts, abs_t) - 1)
        return _load(str(self.dir / self.files[i]), w, h)


@lru_cache(maxsize=64)
def _load(path, w, h):
    return Image.open(path).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)


CLIPS = {n: Clip(n) for n in ["home", "booth", "mobile"]}


@lru_cache(None)
def rounded_mask(w, h, r, top=True, bottom=True):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255, corners=(top, top, bottom, bottom))
    return m


@lru_cache(None)
def laptop_shell(w, h, bar):
    m = 50
    im = Image.new("RGBA", (w + 2 * m, h + bar + 2 * m), (0, 0, 0, 0))
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((m - 6, m - 6, m + w + 6, m + h + bar + 6), radius=22, fill=EMERALD + (70,))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((m - 2, m - 2, m + w + 2, m + h + bar + 2), radius=16, fill=(15, 20, 32, 255), outline=(55, 65, 81, 255), width=2)
    for i, col in enumerate([(248, 113, 113), (251, 191, 36), (52, 211, 153)]):
        cx, cy = m + 22 + i * 22, m + bar // 2
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col + (255,))
    pill_w = min(520, w - 200)
    px = m + (w - pill_w) // 2
    d.rounded_rectangle((px, m + 7, px + pill_w, m + bar - 7), radius=10, fill=(31, 41, 55, 255))
    url = text(URL, 15, "medium", GREY)
    im.alpha_composite(url, (px + (pill_w - url.width) // 2, m + (bar - url.height) // 2 + 1))
    return im, m


def draw_laptop(c, clip, abs_t, x, y, w, a=1.0):
    h, bar = int(w * 0.625), 34
    shell, m = laptop_shell(w, h, bar)
    fr = clip.frame(abs_t, w, h)
    if a >= 0.996:
        put(c, shell, x - m, y - m)
        c.paste(fr, (int(x), int(y + bar)), rounded_mask(w, h, 14, top=False))
    else:
        layer = shell.copy()
        layer.paste(fr, (m, m + bar), rounded_mask(w, h, 14, top=False))
        put(c, layer, x - m, y - m, a)
    return h + bar


@lru_cache(None)
def phone_shell(w, h, pad, r):
    m = 60
    im = Image.new("RGBA", (w + 2 * pad + 2 * m, h + 2 * pad + 2 * m), (0, 0, 0, 0))
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((m - 4, m - 4, m + w + 2 * pad + 4, m + h + 2 * pad + 4), radius=r + pad + 4, fill=EMERALD + (90,))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(30)))
    ImageDraw.Draw(im).rounded_rectangle((m, m, m + w + 2 * pad, m + h + 2 * pad), radius=r + pad, fill=(14, 14, 16, 255), outline=(70, 70, 76, 255), width=3)
    return im, m


def draw_phone(c, clip, abs_t, x, y, w, a=1.0):
    sw, sh = clip.size
    h = int(w * sh / sw)
    pad, r = max(8, int(w * 0.035)), int(w * 0.13)
    shell, m = phone_shell(w, h, pad, r)
    fr = clip.frame(abs_t, w, h)
    if a >= 0.996:
        put(c, shell, x - pad - m, y - pad - m)
        c.paste(fr, (int(x), int(y)), rounded_mask(w, h, r))
    else:
        layer = shell.copy()
        layer.paste(fr, (pad + m, pad + m), rounded_mask(w, h, r))
        put(c, layer, x - pad - m, y - pad - m, a)
    return h


# ---------------------------------------------------------------- timeline
GAP = 0.18
scenes = []


def add_scene(kind, lines, lead=0.3, tail=0.5, **kw):
    starts, t = {}, lead
    for key in lines:
        starts[key] = t
        t += DUR[key] + GAP
    scenes.append(dict(kind=kind, voice=starts, dur=t - GAP + tail, **kw))


def add_demo(layout, lap, phone, chapter, segs, lead=0.3, tail=0.6):
    """segs: (voice, (marker, off), (marker, off), title, caption). The clip plays A->B over the voice line."""
    out, t, prev_b = [], lead, None
    main = CLIPS[lap or phone]
    for vkey, a, b, title, cap in segs:
        ta, tb = main.t(*a), main.t(*b)
        if prev_b is not None:
            ta = max(ta, prev_b)
        tb = max(tb, ta + 0.05)
        dur = DUR[vkey] + GAP
        out.append(dict(voice=vkey, ta=ta, tb=tb, start=t, dur=dur, title=title, cap=cap))
        t += dur
        prev_b = tb
    out[-1]["dur"] += tail
    scenes.append(dict(kind="demo", layout=layout, lap=lap, phone=phone, chapter=chapter, segs=out,
                       dur=t + tail, voice={s["voice"]: s["start"] for s in out}))


CHAPTERS = ["Community", "The idea", "Homepage", "Speaker Booth", "Under the hood"]

add_scene("intro", ["intro1", "intro2"], lead=0.6, tail=0.4)
add_scene("about", ["about1", "about2", "about3"], tail=0.5, chapter=0)
add_scene("solution", ["sol1"], tail=0.5, chapter=1)
add_demo("laptop", "home", None, 2, [
    ("home1", ("start", 0.3), ("ladder", 1.0), "The new homepage", "Pillars, Speaker Booth and streak ladder"),
])
add_demo("phone", None, "mobile", 2, [
    ("home2", ("start", 0.2), ("end", -0.3), "Made for phones too", "Same site, small screen"),
], tail=0.6)
add_demo("laptop", "booth", None, 3, [
    ("booth0", ("start", 0.2), ("start", 2.4), "The Speaker Booth", "Sample topic and sample speech, played in"),
    ("booth1", ("clicked", 0.0), ("speaking", 2.5), "Topic and timer", "30 seconds on the clock"),
    ("booth2", ("speaking", 2.5), ("result", -1.0), "Live waveform and pace", "30 seconds, sped up"),
    ("booth3", ("result", -1.0), ("feedback", -0.2), "Your scorecard", "Pace, filler words, confidence"),
    ("booth4", ("feedback", -0.2), ("feedback", 2.7), "Coach feedback", "Written by Gemini, in plain words"),
    ("streak1", ("feedback", 2.7), ("end", -0.2), "Streak ladder", "A win moves you up. A loss never resets."),
])
add_scene("arch", ["arch1", "arch2", "arch3"], tail=0.5, chapter=4)
add_scene("outro", ["out1"], lead=0.5, tail=2.6)

t = 0.0
for s in scenes:
    s["start"] = t
    t += s["dur"]
TOTAL = t
print(f"TOTAL {TOTAL:.2f}s, {len(scenes)} scenes")
for s in scenes:
    print(f"  {s['kind']:<9} {s.get('layout', ''):<7} start {s['start']:6.1f}  dur {s['dur']:5.1f}")


def vstart(s, key):
    return s["voice"][key]


def clean(line):
    return re.sub(r"\[([^\]]+)\]\(/[^)]*\)", r"\1", line)


# ---------------------------------------------------------------- shared chrome
def chrome(c, chapter, a=1.0):
    put(c, logo(40), 70, 34, a)
    put(c, text("InteractUp Nexus", 26, "bold", WHITE), 120, 40, a)
    if chapter is None:
        return
    sprites = [text(n.upper(), 16, "bold", EMERALD if i == chapter else (DIM if i > chapter else (150, 150, 150)), tracking=2) for i, n in enumerate(CHAPTERS)]
    x = W - 70 - sum(s.width + 30 for s in sprites) + 30
    d = BlendDraw(c)
    for i, spr in enumerate(sprites):
        put(c, spr, x, 46, a)
        if i == chapter:
            d.rectangle((x + 2, 72, x + spr.width - 8, 75), fill=EMERALD + (int(255 * a),))
        x += spr.width + 30


def progress_bar(c, frac):
    BlendDraw(c).rectangle((0, H - 5, int(W * frac), H), fill=EMERALD + (255,))


def captions(c, s, t):
    for key, st in s["voice"].items():
        if st - 0.05 <= t <= st + DUR[key] + 0.1:
            p = min(1, (t - st + 0.05) / 0.25, (st + DUR[key] + 0.1 - t) / 0.25)
            body = para(clean(LINES[key]), 30, "medium", WHITE, 1500, center=True)
            bw, bh = body.width + 56, body.height + 26
            x0, y0 = (W - bw) / 2, H - 30 - bh
            BlendDraw(c).rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=18, fill=(0, 0, 0, int(170 * p)))
            put(c, body, x0 + 28, y0 + 11, p)
            return


# ---------------------------------------------------------------- scene renderers
INK = (11, 13, 18)


def r_intro(c, s, t):
    c.alpha_composite(base("intro"))
    x = 130
    lp = ease_back((t - 0.2) / 0.9)
    if t > 0.2:
        lg = logo(max(8, int(150 * lp)))
        put(c, lg, x + (150 - lg.width) / 2, 230 + (150 - lg.height) / 2)
    rise(c, text("INTRODUCING", 32, "bold", EMERALD, tracking=8), x, 410, t, 0.5)
    rise(c, text("InteractUp", 120, "bold", WHITE), x - 6, 452, t, 0.8, 0.7, 50)
    rise(c, text("Nexus", 120, "bold", SAFFRON), x - 6, 580, t, 1.1, 0.7, 50)
    rise(c, para("A reimagined front door for a student speaking community", 42, "light", WHITE, 760), x, 740, t, 1.6, 0.7)
    rise(c, text("Next.js  ·  Gemini  ·  Google Cloud Run", 26, "medium", GREY, tracking=2), x, 880, t, 2.1, 0.7)
    sp = ease((t - 1.4) / 1.1)
    if sp > 0:
        home, mob = CLIPS["home"], CLIPS["mobile"]
        draw_laptop(c, home, home.t("start", 0.5 + max(0, t - 1.4) * 1.3), 1000, 250 + (1 - sp) * 700, 800, sp)
        draw_phone(c, mob, mob.t("start", 0.4 + max(0, t - 1.4)), 1600, 330 + (1 - sp) * 760, 250, sp)


def stat_card(c, d, x, y, w, h, big, small, p, accent=EMERALD):
    if p <= 0:
        return
    xo = (1 - p) * -40
    d.rounded_rectangle((x + xo, y, x + w + xo, y + h), radius=20, fill=CARD + (int(255 * p),))
    d.rectangle((x + xo, y, x + 8 + xo, y + h), fill=accent + (int(255 * p),))
    put(c, text(big, 64, "bold", accent), x + 44 + xo, y + 20, p)
    put(c, para(small, 30, "medium", GREY, w - 80), x + 46 + xo, y + 108, p)


def r_about(c, s, t):
    c.alpha_composite(base("left"))
    rise(c, text("THE COMMUNITY", 30, "bold", SAFFRON, tracking=6), 130, 130, t, 0.2)
    rise(c, para("InteractUp helps students find their voice.", 76, "bold", WHITE, 1650), 130, 178, t, 0.35, 0.7, 40)
    d = BlendDraw(c)
    a1, a2, a3 = vstart(s, "about1"), vstart(s, "about2"), vstart(s, "about3")
    stat_card(c, d, 130, 320, 520, 210, "5,000+", "members", prog(t, a1 + 0.5, 0.6), SAFFRON)
    stat_card(c, d, 700, 320, 520, 210, "14+", "free initiatives", prog(t, a1 + 2.4, 0.6), SAFFRON)
    stat_card(c, d, 1270, 320, 520, 210, "300+", "students helped to beat stage anxiety", prog(t, a1 + 4.4, 0.6), SAFFRON)
    pillars = ["Peer network", "Fearless impromptu speaking", "Wellness and friendships"]
    for i, name in enumerate(pillars):
        q = prog(t, a2 + 0.2 + 1.9 * i, 0.5)
        if q <= 0:
            continue
        x = 130 + i * 570
        d.rounded_rectangle((x + (1 - q) * -30, 575, x + 520, 665), radius=18, fill=CARD + (int(255 * q),), outline=EMERALD + (int(200 * q),), width=2)
        put(c, text(f"0{i + 1}", 26, "bold", EMERALD), x + 26, 604, q)
        put(c, text(name, 30, "bold", WHITE), x + 84, 604, q)
    pp = prog(t, a3 + 0.1, 0.6)
    if pp > 0:
        d.rounded_rectangle((130, 710, 1790, 850), radius=22, fill=(52, 40, 6, int(235 * pp)), outline=EMERALD + (int(255 * pp),), width=2)
        put(c, text("OUR IDEA", 22, "bold", EMERALD, tracking=4), 170, 735, pp)
        put(c, text("A front door that gets you speaking in under a minute.", 46, "bold", WHITE), 170, 775, pp)
    put(c, text("Facts from interactup.in", 20, "regular", DIM), 130, 880, prog(t, a1 + 0.5, 0.6))


def r_solution(c, s, t):
    c.alpha_composite(base("center"))
    rise(c, text("THE IDEA", 30, "bold", EMERALD, tracking=6), 130, 160, t, 0.2)
    rise(c, para("Practise first. Join in after.", 88, "bold", WHITE, 1600), 128, 210, t, 0.35, 0.7, 40)
    v0, vd = vstart(s, "sol1"), DUR["sol1"]
    chips = [("Topic", "a fresh prompt from Gemini"), ("Speak", "30 seconds, live waveform"), ("Scorecard", "pace, fillers, confidence"), ("Ladder", "wins level you up, losses never reset")]
    d = BlendDraw(c)
    cw, ch, y = 360, 230, 470
    for i, (a, b) in enumerate(chips):
        st = v0 + vd * (0.1 + 0.2 * i)
        if t < st:
            continue
        p = ease_back((t - st) / 0.6)
        al = min(1, (t - st) / 0.35)
        x = 130 + i * (cw + 70)
        cx, cy = x + cw / 2, y + ch / 2
        sc = 0.85 + 0.15 * p
        fill = EMERALD if i == 2 else CARD
        d.rounded_rectangle((cx - cw / 2 * sc, cy - ch / 2 * sc, cx + cw / 2 * sc, cy + ch / 2 * sc), radius=26, fill=fill + (int(255 * al),), outline=EMERALD + (int(255 * al),), width=3)
        put(c, text(f"0{i + 1}", 28, "bold", INK if i == 2 else EMERALD), x + 32, y + 28, al)
        put(c, text(a, 50, "bold", INK if i == 2 else WHITE), x + 32, y + 92, al)
        put(c, para(b, 28, "regular", (70, 55, 8) if i == 2 else GREY, cw - 60), x + 32, y + 156, al)
        if i < 3:
            ap = prog(t, st + 0.3, 0.4)
            ax = x + cw + 12
            d.line((ax, cy, ax + 44 * ap, cy), fill=EMERALD + (int(255 * ap),), width=5)
            if ap > 0.9:
                d.polygon([(ax + 48, cy), (ax + 32, cy - 11), (ax + 32, cy + 11)], fill=EMERALD + (255,))


def seg_at(s, t):
    for sg in s["segs"]:
        if t < sg["start"] + sg["dur"]:
            return sg
    return s["segs"][-1]


PHONE_POINTS = ["Large touch targets", "Visible focus outlines", "No account needed"]


def r_demo(c, s, t):
    c.alpha_composite(base("right"))
    sg = seg_at(s, t)
    lt = t - sg["start"]
    if t < s["segs"][0]["start"]:
        abs_t = s["segs"][0]["ta"]
    else:
        abs_t = sg["ta"] + (sg["tb"] - sg["ta"]) * min(1.0, lt / sg["dur"])
    slide = ease(t / 0.7)
    p = prog(lt, 0.0, 0.45)
    idx = s["segs"].index(sg)
    if s["layout"] == "laptop":
        draw_laptop(c, CLIPS[s["lap"]], abs_t, 90, 150 + (1 - slide) * 600, 1240, slide)
        x = 1420
        put(c, text(f"STEP {idx + 1} OF {len(s['segs'])}" if len(s["segs"]) > 1 else CHAPTERS[s["chapter"]].upper(), 22, "bold", EMERALD, tracking=4), x, 300 + (1 - p) * 20, p)
        title = para(sg["title"], 56, "bold", WHITE, 440)
        put(c, title, x - 2, 345 + (1 - p) * 26, p)
        put(c, para(sg["cap"], 32, "regular", GREY, 430), x, 345 + title.height + 28 + (1 - p) * 26, prog(lt, 0.15, 0.45))
    else:
        draw_phone(c, CLIPS[s["phone"]], abs_t, 1150, 150 + (1 - slide) * 700, 360, slide)
        put(c, text(sg["title"], 76, "bold", WHITE), 150, 380 + (1 - p) * 26, p)
        put(c, para(sg["cap"], 38, "regular", GREY, 820), 152, 480 + (1 - p) * 26, prog(lt, 0.15, 0.45))
        for i, name in enumerate(PHONE_POINTS):
            q = prog(lt, 0.5 + i * 0.5, 0.5)
            BlendDraw(c).rounded_rectangle((150, 600 + i * 84, 650, 666 + i * 84), radius=16, fill=CARD + (int(255 * q),), outline=EMERALD + (int(160 * q),), width=2)
            put(c, text(name, 30, "medium", WHITE), 180, 615 + i * 84, q)


ARCH = [
    ("Your browser", "speech, timer, waveform", 130, 300, GREY, "arch1", 0.0),
    ("Streak on device", "saved locally, no account", 130, 470, SAFFRON, "arch2", 0.0),
    ("Next.js server", "topic and feedback routes", 650, 300, EMERALD, "arch1", 0.3),
    ("Gemini", "topics and coach feedback", 650, 470, EMERALD, "arch1", 0.65),
    ("Built-in fallback", "topics and tips if Gemini is busy", 650, 640, MINT, "arch2", 0.25),
    ("41 automated tests", "scoring, topics, feedback, streaks", 1190, 300, MINT, "arch2", 0.6),
    ("Secret Manager", "holds the API key, server only", 1190, 470, MINT, "arch3", 0.0),
    ("Google Cloud Run", "asia-south1, scales to zero", 1190, 640, EMERALD, "arch3", 0.4),
]


def r_arch(c, s, t):
    c.alpha_composite(base("center"))
    rise(c, text("UNDER THE HOOD", 30, "bold", EMERALD, tracking=6), 130, 140, t, 0.2)
    rise(c, para("Simple, safe, and tested.", 72, "bold", WHITE, 1650), 130, 188, t, 0.35, 0.7, 40)
    d = BlendDraw(c)
    bw, bh = 470, 130
    for name, sub, x, y, col, key, frac in ARCH:
        st = vstart(s, key) + DUR[key] * frac
        q = ease_back((t - st) / 0.55)
        if t < st:
            continue
        al = min(1, (t - st) / 0.3)
        sc = 0.9 + 0.1 * q
        cx, cy = x + bw / 2, y + bh / 2
        d.rounded_rectangle((cx - bw / 2 * sc, cy - bh / 2 * sc, cx + bw / 2 * sc, cy + bh / 2 * sc), radius=20, fill=CARD + (int(255 * al),), outline=col + (int(230 * al),), width=3)
        put(c, text(name, 34, "bold", WHITE), x + 28, y + 24, al)
        put(c, text(sub, 24, "regular", GREY), x + 28, y + 76, al)
    for (x0, y0), (x1, y1), key, frac in [((600, 365), (650, 365), "arch1", 0.2), ((885, 430), (885, 470), "arch1", 0.6),
                                          ((885, 600), (885, 640), "arch2", 0.2), ((1190, 535), (1120, 535), "arch3", 0.15)]:
        ap = prog(t, vstart(s, key) + DUR[key] * frac, 0.4)
        if ap > 0:
            d.line((x0, y0, x0 + (x1 - x0) * ap, y0 + (y1 - y0) * ap), fill=EMERALD + (int(255 * ap),), width=5)
    q = prog(t, vstart(s, "arch3") + DUR["arch3"] * 0.7, 0.6)
    put(c, text("Next.js 16  ·  React 19  ·  TypeScript  ·  Gemini  ·  Google Cloud Run", 28, "medium", GREY, tracking=1), 130, 820, q)


def r_outro(c, s, t):
    c.alpha_composite(base("center"))
    p = ease_back((t - 0.2) / 1.0)
    lg = logo(max(8, int(190 * p)))
    put(c, lg, (W - lg.width) / 2, 230 + (190 - lg.height) / 2, min(1, t / 0.4))
    l1 = text("InteractUp Nexus", 110, "bold", WHITE)
    rise(c, l1, (W - l1.width) / 2, 450, t, 0.4, 0.7, 40)
    l2 = text("Start speaking. Start to be great.", 56, "light", EMERALD)
    rise(c, l2, (W - l2.width) / 2, 590, t, vstart(s, "out1") + DUR["out1"] * 0.4, 0.7)
    l3 = text(f"Try it: {URL}", 30, "medium", WHITE)
    rise(c, l3, (W - l3.width) / 2, 720, t, vstart(s, "out1") + DUR["out1"] + 0.2, 0.7)
    l4 = text(f"Code: {REPO}", 28, "regular", GREY)
    rise(c, l4, (W - l4.width) / 2, 775, t, vstart(s, "out1") + DUR["out1"] + 0.5, 0.7)
    l5 = text("A hackathon reimagining. Not the official InteractUp website.", 24, "regular", DIM)
    rise(c, l5, (W - l5.width) / 2, 835, t, vstart(s, "out1") + DUR["out1"] + 0.8, 0.7)


RENDER = {"intro": r_intro, "about": r_about, "solution": r_solution, "demo": r_demo, "arch": r_arch, "outro": r_outro}


def render(tg):
    c = Image.new("RGBA", (W, H), BG + (255,))
    for s in scenes:
        if s["start"] <= tg < s["start"] + s["dur"]:
            break
    t = tg - s["start"]
    RENDER[s["kind"]](c, s, t)
    if s["kind"] not in ("intro", "outro"):
        chrome(c, s.get("chapter"), ease(t / 0.5))
        progress_bar(c, tg / TOTAL)
    captions(c, s, t)
    arr = np.asarray(c.convert("RGB"))
    k = 1.0
    if s is not scenes[0] and t < 0.3:
        k = t / 0.3
    if t > s["dur"] - 0.3:
        k = min(k, max(0.0, (s["dur"] - t) / 0.3))
    if s is scenes[0]:
        k = min(k, t / 0.6)
    if k < 0.999:
        arr = (arr.astype(np.float32) * k).astype(np.uint8)
    return arr


# ---------------------------------------------------------------- audio (voice + synthesised music + sfx)
SR = 48000


def build_voice():
    track = np.zeros(int((TOTAL + 1) * 24000), np.float32)
    for s in scenes:
        for key, st in s["voice"].items():
            a, _ = sf.read(WORK / "voice" / f"{key}.wav", dtype="float32")
            i = int((s["start"] + st) * 24000)
            track[i : i + len(a)] += a[: len(track) - i]
    track /= max(1e-6, np.abs(track).max()) / 0.92
    sf.write(WORK / "voice_track.wav", track, 24000)


def note(name):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[n] + 12 * (o + 1) - 69) / 12)


def lowpass(x, fc):
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (fr / fc) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def build_music():
    n = int((TOTAL + 1) * SR)
    tt = np.arange(n) / SR
    beat = 60 / 88
    bar = 4 * beat
    chords = [
        (["D3", "A3", "D4", "F#4"], "D2", ["D5", "A5", "F#5", "A5", "D6", "A5", "F#5", "A5"]),
        (["B2", "F#3", "B3", "D4"], "B1", ["D5", "F#5", "B5", "F#5", "D6", "F#5", "B5", "F#5"]),
        (["G2", "D3", "G3", "B3"], "G1", ["B4", "D5", "G5", "D5", "B5", "D5", "G5", "D5"]),
        (["A2", "E3", "A3", "C#4"], "A1", ["C#5", "E5", "A5", "E5", "C#6", "E5", "A5", "E5"]),
    ]
    pad, arp_l, bass = np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32)
    xf = 1.2
    for b in range(int(math.ceil(TOTAL / bar)) + 1):
        chord, root, arp = chords[b % 4]
        s0, s1 = b * bar - xf / 2, (b + 1) * bar + xf / 2
        i0, i1 = max(0, int(s0 * SR)), min(n, int(s1 * SR))
        if i0 >= n:
            break
        seg = tt[i0:i1]
        env = np.sin(np.clip((seg - s0) / xf, 0, 1) * np.clip((s1 - seg) / xf, 0, 1) * np.pi / 2) ** 2
        for nm in chord:
            f = note(nm)
            v = np.zeros_like(seg)
            for det in (-0.0035, 0.0, 0.0035):
                for k in range(1, 5):
                    v += np.sin(2 * np.pi * f * (1 + det) * k * seg + k * 0.7 + det * 900) / (k**1.6)
            pad[i0:i1] += (v * env * 0.02).astype(np.float32)
        benv = np.clip((seg - s0) / 0.4, 0, 1) * np.clip((s1 - seg) / 0.8, 0, 1)
        bass[i0:i1] += (np.sin(2 * np.pi * note(root) * seg) * benv * 0.085).astype(np.float32)
        for j, nm in enumerate(arp):
            st = b * bar + j * beat / 2
            if st >= TOTAL:
                break
            a0 = int(st * SR)
            a1 = min(n, a0 + int(0.9 * SR))
            q = np.arange(a1 - a0) / SR
            f = note(nm)
            v = (np.sin(2 * np.pi * f * q) + 0.25 * np.sin(4 * np.pi * f * q)) * np.exp(-q / 0.28) * np.clip(q / 0.006, 0, 1)
            arp_l[a0:a1] += (v * 0.028 * (0.85 if j % 2 else 1.0)).astype(np.float32)
    pad, arp_l = lowpass(pad, 1500), lowpass(arp_l, 4200)
    d = int(beat * 0.75 * SR)
    arp_r = np.zeros_like(arp_l)
    arp_r[d:] = arp_l[:-d] * 0.55
    left, right = pad + bass + arp_l, pad + bass + arp_r
    ir_len = int(2.6 * SR)
    q = np.arange(ir_len) / SR
    out = []
    for ch, seed in ((left, 1), (right, 2)):
        ir = lowpass(np.random.default_rng(seed).standard_normal(ir_len).astype(np.float32) * np.exp(-q / 0.55), 5000)
        nfft = 1 << (len(ch) + ir_len - 1).bit_length()
        wet = np.fft.irfft(np.fft.rfft(ch, nfft) * np.fft.rfft(ir, nfft), nfft)[: len(ch)].astype(np.float32)
        out.append(ch / (np.abs(ch).max() + 1e-9) * 0.7 + wet / (np.abs(wet).max() + 1e-9) * 0.45)
    mus = np.stack(out, 1)
    fade = np.ones(n, np.float32)
    fi, fo, end = int(2.0 * SR), int(4.0 * SR), int(TOTAL * SR)
    fade[:fi] = np.linspace(0, 1, fi)
    fade[end - fo : end] = np.linspace(1, 0, fo)
    fade[end:] = 0
    mus *= fade[:, None]
    mus /= np.abs(mus).max() / 0.6
    sf.write(WORK / "music.wav", mus, SR)


def build_sfx():
    n = int((TOTAL + 1) * SR)
    fx = np.zeros((n, 2), np.float32)
    rng = np.random.default_rng(3)

    def add(at, sig, gain):
        i = int(at * SR)
        j = min(n, i + len(sig))
        if 0 <= i < n:
            fx[i:j] += sig[: j - i, None] * gain

    def whoosh(dur=0.7):
        m = int(dur * SR)
        X = np.fft.rfft(rng.standard_normal(m).astype(np.float32))
        X *= np.exp(-((np.fft.rfftfreq(m, 1 / SR) - 1800) / 1500) ** 2)
        s = np.fft.irfft(X, m).astype(np.float32) * np.sin(np.pi * np.linspace(0, 1, m)) ** 2
        return s / (np.abs(s).max() + 1e-9)

    def impact():
        q = np.arange(int(1.6 * SR)) / SR
        boom = np.sin(2 * np.pi * (48 + 40 * np.exp(-q / 0.08)) * q) * np.exp(-q / 0.45)
        return (boom + sum(np.sin(2 * np.pi * f * q) for f in (587.3, 880.0, 1174.7)) * np.exp(-q / 0.6) * 0.12).astype(np.float32)

    def alarm():
        q = np.arange(int(0.9 * SR)) / SR
        return ((np.sin(2 * np.pi * 784 * q) + np.where(q > 0.18, np.sin(2 * np.pi * 1175 * np.clip(q - 0.18, 0, None)), 0)) * np.exp(-q / 0.35) * 0.5).astype(np.float32)

    add(0.4, impact(), 0.4)
    for s in scenes[1:]:
        add(s["start"] - 0.35, whoosh(), 0.09)
    for s in scenes:
        if s["kind"] == "demo":
            for sg in s["segs"]:
                if sg["voice"] == "booth3":
                    add(s["start"] + sg["start"], impact(), 0.25)
                if sg["voice"] == "streak1":
                    add(s["start"] + sg["start"] + 0.1, alarm(), 0.12)
    sf.write(WORK / "sfx.wav", fx, SR)


def mix_audio():
    fc = ("[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,asplit=2[v][vk];[1:a]volume=0.28[m];"
          "[m][vk]sidechaincompress=threshold=0.04:ratio=4:attack=60:release=700:makeup=1[md];[2:a]volume=1.0[s];"
          "[v][md][s]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(WORK / "voice_track.wav"), "-i", str(WORK / "music.wav"), "-i", str(WORK / "sfx.wav"),
                    "-filter_complex", fc, "-map", "[a]", "-t", f"{TOTAL:.3f}", str(WORK / "mix.wav")], check=True)


def main():
    if PREVIEW:
        pdir = WORK / "preview"
        pdir.mkdir(parents=True, exist_ok=True)
        for tg in PREVIEW:
            Image.fromarray(render(tg)).save(pdir / f"p_{tg:06.2f}.png")
        print("PREVIEW_DIR", pdir)
        return
    build_voice()
    build_music()
    build_sfx()
    mix_audio()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", str(WORK / "mix.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
    nframes = int(TOTAL * FPS)
    for i in range(nframes):
        enc.stdin.write(render(i / FPS).tobytes())
        if i % 300 == 0:
            print(f"frame {i}/{nframes}", flush=True)
    enc.stdin.close()
    enc.wait()
    print("WROTE", OUT, f"{TOTAL:.1f}s")


if __name__ == "__main__":
    main()
