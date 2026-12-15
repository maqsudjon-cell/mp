"""Build the rehearsal video: original audio, our parody lines as subtitles, title cards.

Usage: python -I build.py <clips_dir> <work_dir> <out_mp4>
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CLIPS, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(WORK, exist_ok=True)
W, H = 1280, 720
PIC_H, BAR = 544, 88            # 2.35:1 picture, black bars top/bottom
FPS = "24000/1001"

AV = "/System/Library/Fonts/Avenir Next.ttc"
AT = "/System/Library/Fonts/Supplemental/AmericanTypewriter.ttc"
GI = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"
def av(size, face):   # 0 Bold, 2 Demi Bold, 5 Medium, 7 Regular
    return ImageFont.truetype(AV, size, index=face)
def at(size, face):   # 0 Regular, 2 Bold, 3 Semibold
    return ImageFont.truetype(AT, size, index=face)

ROLE = {  # name, colour (same as the script page, dark theme)
    "F": ("FORREST", "#8ab8ff"), "Y": ("YOUNG FORREST", "#62d3a6"),
    "J": ("JENNY", "#ff8ab8"), "D": ("BUS DRIVER", "#ffa070"),
    "B1": ("BOY 1", "#d6c6ba"), "B2": ("BOY 2", "#d6c6ba"), "B3": ("BOY 3", "#d6c6ba"),
    "K1": ("BULLY 1", "#d6c6ba"), "K2": ("BULLY 2", "#d6c6ba"), "K3": ("BULLY 3", "#d6c6ba"),
    "U": ("BUBBA", "#f2b862"),
}

# ---------------------------------------------------------------- script v2
# line: (cue, role, vo, text, [(src_start, src_end, chunk_text or None), ...])
SCENES = [
 dict(key="s1", n="1", title="Skameyka", en="The bench", tag="1 / 4 · SKAMEYKA",
      src="1_bench.mp4", crop="1892:804:14:138", segs=[(0.5, 46.0)], fin=0.6, fout=1.0,
      roles=["F"],
      lines=[
  ("1.01", "F", 0, "Hello. I'm Forrest. Forrest Gump.", [(12.86, 17.44, None)]),
  ("1.02", "F", 0, "Would you like a chocolate?", [(23.14, 24.68, None)]),
  ("1.03", "F", 0, "I bought them for my English teacher... but I ate half.", [(27.40, 30.72, None)]),
  ("1.04", "F", 0, "My mama always says: English is like a box of chocolates.", [(32.88, 37.92, None)]),
  ("1.05", "F", 0, "They all look sweet... until you bite into an irregular verb.", [(39.76, 42.10, None)]),
 ]),
 dict(key="s2", n="2", title="Avtobus", en="First day", tag="2 / 4 · AVTOBUS",
      src="2e_bus_danb.mp4", crop="1920:818:0:22", decimate=True, segs=[(9.5, 148.5)], fin=0.6, fout=1.0,
      roles=["F", "Y", "J", "D", "B1"],
      lines=[
  ("2.01", "F", 1, "I'll never forget my first day at AIFU. I was a lot shorter back then.", [(11.22, 15.44, None)]),
  ("2.02", "D", 0, "First day, honey?", [(19.12, 20.42, None)]),
  ("2.03", "Y", 0, "Yes, ma'am. Mama says from today it's English only.", [(21.26, 23.80, None)]),
  ("2.04", "D", 0, "Good. This bus speaks English too.", [(24.76, 26.26, None)]),
  ("2.05", "Y", 0, "My name is Forrest Gump.", [(30.00, 31.78, None)]),
  ("2.06", "D", 0, "Nice to meet you, Forrest.", [(33.18, 34.10, None)]),
  ("2.07", "Y", 0, "Mama! I'm speaking English!", [(34.88, 36.80, None)]),
  ("2.08", "B1", 0, "Sorry. IELTS eight only.", [(49.56, 51.20, None)]),
  ("2.09", "B2", 0, "Natives only.", [(54.26, 54.88, None)]),
  ("2.10", "B3", 0, "No IELTS, no seat.", [(63.38, 65.00, None)]),
  ("2.11", "F", 0, "Back then, my English was... not perfect. I couldn't even say “th”. I thought the Present Perfect was a perfect present... and a false friend was a boy who copies your homework. But then... I heard the most beautiful English I had ever heard.",
     [(67.96, 72.95, "Back then, my English was... not perfect. I couldn't even say “th”.", 1),
      (74.72, 77.50, "I thought the Present Perfect was a perfect present..."),
      (77.68, 80.70, "...and a false friend was a boy who copies your homework."),
      (80.92, 88.00, "But then... I heard the most beautiful English I had ever heard.")]),
  ("2.12", "J", 0, "Sit with me. I don't have IELTS either.", [(88.16, 90.50, None)]),
  ("2.13", "F", 1, "She was beautiful. And her grammar? Even more beautiful.", [(94.08, 100.28, None)]),
  ("2.14", "J", 0, "Well? Sit down, or we'll be late for the lecture!", [(101.10, 102.98, None)]),
  ("2.15", "J", 0, "Why are your legs like that?", [(108.50, 110.10, None)]),
  ("2.16", "Y", 0, "Oh, these? These are my grammar braces.", [(110.84, 112.40, None)]),
  ("2.17", "Y", 0, "They keep my sentences nice and straight.", [(112.64, 114.72, None)]),
  ("2.18", "F", 1, "We talked all the way to the university. In English!", [(115.72, 120.20, None)]),
  ("2.19", "Y", 0, "Mama says if I wear them every day, one day I'll speak the Queen's English.", [(120.56, 125.16, None)]),
  ("2.20", "F", 1, "Before that day, the only one who spoke English with me... was Google Translate.", [(125.54, 128.38, None)]),
  ("2.21", "J", 0, "How is your English so good?", [(129.80, 131.16, None)]),
  ("2.22", "Y", 0, "Mama always says practice makes perfect.", [(131.88, 134.22, None)]),
  ("2.23", "J", 0, "I'm Jenny.", [(136.20, 136.84, None)]),
  ("2.24", "Y", 0, "Nice to meet you, Jenny.", [(138.28, 139.84, None)]),
  ("2.25", "F", 1, "From that day on, Jenny and I were like plov and carrots. You can't cook one without the other.", [(140.82, 144.60, None)]),
 ]),
 dict(key="s3", n="3", title="Yugur!", en="Run", tag="3 / 4 · YUGUR!",
      src="3_run.mp4", crop="1920:816:0:132", segs=[(0.0, 105.0)], fin=0.4, fout=1.2,
      roles=["J", "K1", "F"],
      lines=[
  ("3.01", "K1", 0, "Hey, Forrest!", [(2.44, 3.70, None)]),
  ("3.02", "K1", 0, "Did you do the independent work?", [(3.86, 7.52, None)]),
  ("3.03", "K2", 0, "Let us copy it!", [(7.68, 8.84, None)]),
  ("3.04", "J", 0, "Don't give it to them!", [(9.06, 11.02, None)]),
  ("3.05", "J", 0, "Run, Forrest! Run!", [(12.34, 14.92, None)]),
  ("3.06", "K2", 0, "Bikes! Go, go, go!", [(15.70, 16.46, None)]),
  ("3.07", "K1", 0, "Hurry! The deadline is tonight!", [(16.88, 18.74, None)]),
  ("3.08", "K3", 0, "Come back, Forrest! We only need the first page!", [(19.24, 22.60, None)]),
  ("3.09", "J", 0, "Faster, Forrest! Faster!", [(24.02, 27.94, None)]),
  ("3.10", "K3", 0, "Just one page, please!", [(30.00, 31.04, None)]),
  ("3.11", "J", 0, "Go, Forrest! Go!", [(45.86, 48.58, None)]),
  ("3.12", "F", 0, "And then... something incredible happened. I ran faster than any deadline.", [(80.24, 86.14, None)]),
  ("3.13", "F", 0, "And from that day on, nobody ever copied my homework again.", [(89.80, 95.58, None)]),
 ]),
 dict(key="s4", n="B", title="Bubba", en="Tenses", tag="BONUS · BUBBA",
      src="4_bubba.mp4", crop="1920:816:0:132",
      segs=[(21.0, 34.9), (38.75, 52.3), (77.4, 117.2)], xfade=[0.0, 0.0, 0.6], fin=0.5, fout=1.2,
      roles=["F", "U"],
      lines=[
  ("B.01", "F", 1, "In the army, I met my best friend, Bubba. Bubba was a real English genius. He loved only two things: tenses... and plov.",
     [(21.44, 26.40, "In the army, I met my best friend, Bubba."),
      (27.28, 34.70, "Bubba was a real English genius. He loved only two things: tenses... and plov.")]),
  ("B.02", "U", 0, "Grammar is easy, Forrest. There are only twelve tenses, and I know every single one by heart.", [(38.92, 45.16, None)]),
  ("B.03", "U", 0, "After the army, I'm gonna open my own English course. Bubba Gump English!", [(45.98, 51.76, None)]),
  ("B.04", "U", 0, "Tenses are the heart of the English language, Forrest. Listen.", [(77.74, 81.24, None)]),
  ("B.05", "U", 0, "Present Simple, Present Continuous, Present Perfect, Present Perfect Continuous.", [(81.98, 86.74, None)]),
  ("B.06", "U", 0, "Past Simple, Past Continuous, Past Perfect, Past Perfect Continuous.", [(87.02, 94.70, None)]),
  ("B.07", "U", 0, "Future Simple, Future Continuous, Future Perfect, Future Perfect Continuous.", [(95.54, 101.22, None)]),
  ("B.08", "U", 0, "Then there's passive voice, reported speech, conditionals, gerunds, phrasal verbs...", [(101.50, 110.22, None)]),
  ("B.09", "U", 0, "And plov. That's all.", [(112.86, 114.68, None)]),
 ]),
]

# Card and bar texts for this project. Another project (DUB_PROJECT=robot) brings its own ROLE, SCENES and
# TEXT from <name>.py next to this file; the engine below is shared.
TEXT = dict(bar="FORREST GUMP: AIFU EDITION", title="Forrest Gump",
            chips=[["F", "Y", "J", "D"], ["B1", "K1", "U"]], group={"B1": "BOYS", "K1": "BULLIES"},
            vid="S", icon=None)
PROJECT = os.environ.get("DUB_PROJECT", "gump")
if PROJECT != "gump":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    _proj = __import__(PROJECT)
    ROLE, SCENES, TEXT = _proj.ROLE, _proj.SCENES, _proj.TEXT

# ---------------------------------------------------------------- timing
def seg_layout(sc):
    """Output start of each segment (scene-local), and scene length."""
    xf = sc.get("xfade", [0.0] * len(sc["segs"]))
    starts, t = [], 0.0
    for i, (a, b) in enumerate(sc["segs"]):
        t -= xf[i] if i else 0.0
        starts.append(t)
        t += b - a
    return starts, t

def to_out(sc, src_t):
    starts, _ = seg_layout(sc)
    for (a, b), o in zip(sc["segs"], starts):
        if a - 0.01 <= src_t <= b + 0.01:
            return src_t - a + o
    raise ValueError(f"{sc['key']}: {src_t} outside segments")

def nwords(t):
    return sum(1 for w in t.split() if any(c.isalpha() for c in w))

def events(sc):
    _, length = seg_layout(sc)
    ev = []
    for cue, role, vo, text, spans in sc["lines"]:
        for sp in spans:
            s, e, chunk = sp[:3]
            ev.append(dict(cue=cue, role=role, vo=(sp[3] if len(sp) > 3 else vo), text=chunk or text,
                           s=to_out(sc, s), e=to_out(sc, e)))
    ev.sort(key=lambda x: x["s"])   # stable: lines already in time order keep their order
    for i, x in enumerate(ev):
        show = max(0.05, x["s"] - 0.15)
        need = 0.6 + 0.30 * nwords(x["text"])
        hide = max(x["e"] + 0.45, show + need)
        if i + 1 < len(ev):
            hide = min(hide, ev[i + 1]["s"] - 0.15 - 0.05)
        hide = min(hide, length - sc["fout"] - 0.05)
        x["show"], x["hide"] = round(show, 3), round(hide, 3)
    return ev, length

# ---------------------------------------------------------------- drawing
def spaced(draw, xy, text, font, fill, spacing, anchor_center=False):
    widths = [font.getlength(c) for c in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for c, w in zip(text, widths):
        draw.text((x, y), c, font=font, fill=fill)
        x += w + spacing
    return total

def wrap(text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    if len(lines) == 2 and font.getlength(lines[1]) < 0.45 * font.getlength(lines[0]):
        # balance two lines
        words = text.split(); best = None
        for k in range(1, len(words)):
            a, b = " ".join(words[:k]), " ".join(words[k:])
            m = max(font.getlength(a), font.getlength(b))
            if font.getlength(a) <= maxw and font.getlength(b) <= maxw and (best is None or m < best[0]):
                best = (m, [a, b])
        if best:
            lines = best[1]
    return lines

F_TOP = av(14, 2)
F_LAB = av(16, 0)
F_TAG = av(15, 5)
F_SUB = av(31, 5)

def top_bar(img, tag):
    d = ImageDraw.Draw(img)
    spaced(d, (36, 36), TEXT["bar"], F_TOP, (190, 172, 156, 230), 2.2)
    wt = sum(F_TOP.getlength(c) for c in tag) + 2.2 * (len(tag) - 1)
    spaced(d, (W - 36 - wt, 36), tag, F_TOP, (190, 172, 156, 230), 2.2)
    mid = "ASL OVOZ · MASHQ VERSIYASI"
    spaced(d, (W / 2, 36), mid, F_TOP, (240, 205, 136, 235), 2.2, anchor_center=True)

def sub_image(tag, ev=None):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    top_bar(img, tag)
    if ev is None:
        return img
    name, col = ROLE[ev["role"]]
    lines = wrap(ev["text"], F_SUB, 1160)
    lh = 38
    bottom = H - 14
    text_top = bottom - lh * len(lines)
    lab_top = text_top - 24
    if lab_top < H - BAR + 4:   # block reaches into the picture: soft shade behind it
        shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        y0 = lab_top - 18
        for y in range(int(y0), H - BAR + 1):
            a = int(170 * min(1, (y - y0) / 22))
            sd.line([(0, y), (W, y)], fill=(0, 0, 0, a))
        img = Image.alpha_composite(img, shade)
    # shadow layer
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdr = ImageDraw.Draw(sh)
    for i, ln in enumerate(lines):
        sdr.text((W / 2, text_top + i * lh), ln, font=F_SUB, fill=(0, 0, 0, 255), anchor="ma")
    sh = sh.filter(ImageFilter.GaussianBlur(2.2))
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)
    label = f"{ev['cue']}  ·  {name}"
    tagtxt = "  ovoz ortda" if ev["vo"] else "  ekranda"
    wl = sum(F_LAB.getlength(c) for c in label) + 1.6 * (len(label) - 1)
    wt = F_TAG.getlength(tagtxt)
    x0 = W / 2 - (wl + wt) / 2
    spaced(d, (x0, lab_top), label, F_LAB, col, 1.6)
    d.text((x0 + wl, lab_top + 1), tagtxt, font=F_TAG, fill=(170, 156, 145, 255))
    for i, ln in enumerate(lines):
        d.text((W / 2, text_top + i * lh), ln, font=F_SUB, fill=(255, 255, 255, 255), anchor="ma")
    return img

def icon(size_w, angle_deg=-18):
    return TEXT["icon"](size_w, angle_deg) if TEXT.get("icon") else feather(size_w, angle_deg)

def feather(size_w, angle_deg=-18, color=(246, 236, 222)):
    """Stylised feather drawn at 4x and downsampled (antialiased)."""
    k = 4
    w, h = size_w * k, int(size_w * 0.55) * k
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p0, p1, p2 = (0.04 * w, 0.80 * h), (0.50 * w, 0.62 * h), (0.97 * w, 0.18 * h)
    def bez(t):
        return ((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0], (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1])
    def tan(t):
        x = 2*(1-t)*(p1[0]-p0[0]) + 2*t*(p2[0]-p1[0]); y = 2*(1-t)*(p1[1]-p0[1]) + 2*t*(p2[1]-p1[1])
        n = math.hypot(x, y); return x/n, y/n
    N = 140
    for i in range(N):
        t = 0.16 + 0.80 * i / (N - 1)
        x, y = bez(t); tx, ty = tan(t)
        env = math.sin(math.pi * (t - 0.16) / 0.80) ** 0.65
        for side, scale in ((1, 0.40), (-1, 0.28)):
            L = env * scale * w * (0.9 + 0.1 * math.sin(i * 1.7))
            ang = math.radians(32) * side
            dx = tx * math.cos(ang) - ty * math.sin(ang)
            dy = tx * math.sin(ang) + ty * math.cos(ang)
            # barbs point back towards the base, slightly curved
            ex, ey = x - dx * L * 0.55 + (-ty) * side * L * 0.5, y - dy * L * 0.55 + (tx) * side * L * 0.5
            d.line([(x, y), (ex, ey)], fill=color + (175,), width=int(1.3 * k))
    pts = [bez(i / 200) for i in range(201)]
    d.line(pts, fill=color + (255,), width=int(2.8 * k))
    im = im.rotate(angle_deg, resample=Image.BICUBIC, expand=True)
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)

def card_bg():
    base, warm_rgb = TEXT.get("bg", ((28, 15, 9), (78, 46, 29)))
    bg = Image.new("RGB", (W, H), base)
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W * 0.12, H * 0.05, W * 0.88, H * 1.0], fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    warm = Image.new("RGB", (W, H), warm_rgb)
    return Image.composite(warm, bg, glow).convert("RGBA")

def chips(d, y, roles, center=True):
    items = []
    for r in roles:
        name, col = ROLE[r]
        g = TEXT.get("group", {}).get(r)
        if g:
            name, col = (g, col) if isinstance(g, str) else g
        items.append((name, col))
    f = av(17, 0)
    widths = [sum(f.getlength(c) for c in n) + 1.6 * (len(n) - 1) + 34 for n, _ in items]
    gap = 14
    x = W / 2 - (sum(widths) + gap * (len(items) - 1)) / 2
    for (n, col), wd in zip(items, widths):
        d.rounded_rectangle([x, y, x + wd, y + 36], radius=18, outline=col, width=2)
        spaced(d, (x + 17, y + 8), n, f, col, 1.6)
        x += wd + gap

def scene_card(sc, length):
    img = card_bg()
    d = ImageDraw.Draw(img)
    top = "BONUS" if sc["n"] == "B" else f"SAHNA {sc['n']} / {len(SCENES)}"
    spaced(d, (W / 2, 190), top, av(18, 2), (240, 205, 136), 4, anchor_center=True)
    d.text((W / 2, 228), sc["title"], font=at(100, 3), fill=(248, 238, 224), anchor="ma")
    d.text((W / 2, 352), sc["en"], font=ImageFont.truetype(GI, 38), fill=(224, 184, 120), anchor="ma")
    fe = icon(210, -12)
    img.alpha_composite(fe, (int(W / 2 - fe.width / 2), 372))
    chips(d, 516, sc["roles"])
    mm, ss = divmod(int(round(length)), 60)
    d.text((W / 2, 578), f"{mm}:{ss:02d}", font=av(20, 5), fill=(171, 156, 145), anchor="ma")
    return img.convert("RGB")

def intro_card():
    img = card_bg()
    d = ImageDraw.Draw(img)
    fe = icon(230, -14)
    img.alpha_composite(fe, (int(W / 2 - fe.width / 2), 40))
    d.text((W / 2, 168), TEXT["title"], font=at(92, 3), fill=(248, 238, 224), anchor="ma")
    spaced(d, (W / 2, 286), "AIFU EDITION", av(22, 2), (240, 205, 136), 7, anchor_center=True)
    d.text((W / 2, 344), "Asl ovoz · mashq versiyasi", font=av(32, 5), fill=(240, 232, 222), anchor="ma")
    d.text((W / 2, 392), "Pastdagi matn: bizning gaplar. Rangi: kim gapiradi.", font=av(24, 7), fill=(200, 186, 174), anchor="ma")
    for k, row in enumerate(TEXT["chips"]):
        chips(d, 452 + 50 * k, row)
    d.text((W / 2, 580), "«ekranda»: lab koʻrinadi   ·   «ovoz ortda»: lab koʻrinmaydi", font=av(21, 5), fill=(171, 156, 145), anchor="ma")
    return img.convert("RGB")

def outro_card():
    img = card_bg()
    d = ImageDraw.Draw(img)
    d.text((W / 2, 160), "Navbat sizda!", font=at(88, 3), fill=(248, 238, 224), anchor="ma")
    fe = icon(210, -12)
    img.alpha_composite(fe, (int(W / 2 - fe.width / 2), 262))
    d.text((W / 2, 418), "Har kim oʻz gaplarini saytda, videoga qarab yozadi.", font=av(27, 5), fill=(240, 232, 222), anchor="ma")
    d.text((W / 2, 460), "Tasdiqlangan ovozlar asl ovoz oʻrniga qoʻyiladi.", font=av(27, 5), fill=(240, 232, 222), anchor="ma")
    d.text((W / 2, 528), "maqsudjon.com/dub", font=av(34, 2), fill=(240, 205, 136), anchor="ma")
    return img.convert("RGB")

# ---------------------------------------------------------------- ffmpeg
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED:", " ".join(cmd)[:400]); print(r.stderr[-3000:]); sys.exit(1)
    return r.stderr

ENC_V = ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-tune", "film", "-pix_fmt", "yuv420p",
         "-r", FPS, "-g", "48", "-video_track_timescale", "24000"]
ENC_A = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]

def render_card(img, name, dur):
    png = os.path.join(WORK, name + ".png"); img.save(png)
    out = os.path.join(WORK, name + ".mkv")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", FPS, "-t", str(dur), "-i", png,
         "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo",
         "-filter_complex", f"[0:v]format=yuv420p,fade=t=in:st=0:d=0.45,fade=t=out:st={dur-0.45}:d=0.45[v]",
         "-map", "[v]", "-map", "1:a", *ENC_V, *ENC_A, out])
    return out

def pic_filter(sc, w, h):
    """The scene's picture fitted to w x h. A film clip: cropped to its picture (sc["crop"], no black bars) and scaled.
    A full-frame clip (no "crop", e.g. 16:9 TV animation): scaled whole, black at the sides or top and bottom."""
    if sc.get("crop"):
        return f"crop={sc['crop']},scale={w}:{h}:flags=lanczos,setsar=1"
    return (f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")

def seg_video(sc, i, tail):
    """Filters for segment i's picture, ending in [v{i}]. sc["freeze"] lists (src_from, src_to) spans to cover with
    the frame just before them, e.g. a title card cut into a clip; the sound keeps playing."""
    a, b = sc["segs"][i]
    dec = "decimate=cycle=5," if sc.get("decimate") else ""
    head = f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,{dec}fps={FPS},{tail}"
    spans = [(f, t) for f, t in sc.get("freeze", []) if a <= f < b]
    if not spans:
        return [f"{head}[v{i}]"]
    rate = 24000 / 1001
    out, cur = [f"{head}[fz{i}_0]"], f"fz{i}_0"
    for k, (f, t) in enumerate(spans):
        first = max(1, math.floor((f - a) * rate) - 1)       # one frame of margin on each side
        last = math.ceil((min(t, b) - a) * rate) + 1
        nxt = f"v{i}" if k == len(spans) - 1 else f"fz{i}_{k + 1}"
        out.append(f"[{cur}]split[fa{i}_{k}][fb{i}_{k}];"
                   f"[fa{i}_{k}][fb{i}_{k}]freezeframes=first={first}:last={last}:replace={first - 1}[{nxt}]")
        cur = nxt
    return out

def scene_filters(sc, length):
    xf = sc.get("xfade", [0.0] * len(sc["segs"]))
    vf_tail = pic_filter(sc, 1280, PIC_H)
    parts = []
    for i, (a, b) in enumerate(sc["segs"]):
        parts += seg_video(sc, i, vf_tail)
        parts.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,aresample=48000[a{i}]")
    # join segments
    starts, _ = seg_layout(sc)
    cur_v, cur_a = "v0", "a0"
    for i in range(1, len(sc["segs"])):
        if xf[i] > 0:
            off = starts[i]
            parts.append(f"[{cur_v}][v{i}]xfade=transition=fade:duration={xf[i]}:offset={off:.3f}[vj{i}]")
            parts.append(f"[{cur_a}][a{i}]acrossfade=d={xf[i]}[aj{i}]")
        else:
            parts.append(f"[{cur_a}]afade=t=out:st={starts[i]-0.15:.3f}:d=0.15[ao{i}]")
            parts.append(f"[a{i}]afade=t=in:st=0:d=0.15[ai{i}]")
            parts.append(f"[{cur_v}][ao{i}][v{i}][ai{i}]concat=n=2:v=1:a=1[vc{i}][aj{i}]")
            parts.append(f"[vc{i}]settb=1001/24000[vj{i}]")
        cur_v, cur_a = f"vj{i}", f"aj{i}"
    fin, fout = sc["fin"], sc["fout"]
    parts.append(f"[{cur_v}]pad=1280:720:0:{BAR}:black,fade=t=in:st=0:d={fin},fade=t=out:st={length-fout:.3f}:d={fout}[vb]")
    parts.append(f"[1:v]format=rgba,fps={FPS}[sub]")
    parts.append(f"[vb][sub]overlay=0:0:eof_action=repeat:format=auto,format=yuv420p[vout]")
    parts.append(f"[{cur_a}]afade=t=in:st=0:d={fin},afade=t=out:st={length-fout:.3f}:d={fout}[aout]")
    return ";".join(parts)

def render_scene(sc):
    ev, length = events(sc)
    done = os.path.join(WORK, f"{sc['key']}.mkv")
    if os.path.exists(done) and os.path.getsize(done) > 0:
        return done, ev, length
    # subtitle stream as an image sequence with durations
    base = os.path.join(WORK, f"{sc['key']}_base.png")
    sub_image(sc["tag"]).save(base)
    lst = ["ffconcat version 1.0"]
    t = 0.0
    for i, e in enumerate(ev):
        p = os.path.join(WORK, f"{sc['key']}_{i:02d}.png")
        sub_image(sc["tag"], e).save(p)
        if e["show"] > t:
            lst += [f"file '{base}'", f"duration {e['show'] - t:.3f}"]
        lst += [f"file '{p}'", f"duration {e['hide'] - e['show']:.3f}"]
        t = e["hide"]
    lst += [f"file '{base}'", f"duration {max(0.1, length - t):.3f}", f"file '{base}'"]
    lp = os.path.join(WORK, f"{sc['key']}_subs.ffconcat")
    open(lp, "w").write("\n".join(lst) + "\n")
    # pass 1: render with raw audio
    raw = os.path.join(WORK, f"{sc['key']}_raw.mkv")
    run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(CLIPS, sc["src"]), "-f", "concat", "-safe", "0", "-i", lp,
         "-filter_complex", scene_filters(sc, length), "-map", "[vout]", "-map", "[aout]",
         "-t", f"{length:.3f}", *ENC_V, *ENC_A, raw])
    # loudness: measure, then linear normalisation to -16 LUFS
    m = run(["ffmpeg", "-hide_banner", "-i", raw, "-vn", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(m[m.rfind("{"):m.rfind("}") + 1])
    ln = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    out = os.path.join(WORK, f"{sc['key']}.mkv")
    run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:v", "copy", "-af", ln + ",aresample=48000", *ENC_A, out])
    return out, ev, length

if __name__ == "__main__":
    pieces, report = [], []
    pieces.append(render_card(intro_card(), "card_intro", 6.0))
    for sc in SCENES:
        _, length = seg_layout(sc)
        pieces.append(render_card(scene_card(sc, length), f"card_{sc['key']}", 3.0))
        out, ev, length = render_scene(sc)
        pieces.append(out)
        report.append({"scene": sc["key"], "length": round(length, 2), "events": ev})
    pieces.append(render_card(outro_card(), "card_outro", 6.0))
    lst = os.path.join(WORK, "all.ffconcat")
    open(lst, "w").write("ffconcat version 1.0\n" + "".join(f"file '{p}'\n" for p in pieces))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT])
    json.dump(report, open(os.path.join(WORK, "timeline.json"), "w"), indent=1)
    print("done", OUT)
