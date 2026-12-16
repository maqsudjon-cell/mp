"""One film for the class: the four AIFU Edition films in a row (Forrest Gump, The Wild Robot, Kung Fu Panda, Rick and
Morty), with an opening card for the whole programme and a closing card for the whole group.

    python -I program.py <out_dir> <clips_root> <gump_work> <robot_work> <panda_work> <rick_work>

Made from the finished films (run final_mix.py ... film for each first). Each film's picture comes from
<out_dir>/<name>.mp4 (and -subtitles.mp4) up to its cast card, which is held and faded out; the film's last card (the
footage credit) is left out, since the closing card names the footage of all four. The sound comes from each film's own
<work>/film/film_audio.wav, not from the mp4's AAC, so it is encoded only once. Under the opening card: Gump's running
theme (S3 from 72 s, not the stretch its credits use). Under the closing card, the last film's credits music goes on
without a break, made longer from the same stem at the film's own level.
Writes <out_dir>/aifu-edition-4-films.mp4 and -subtitles.mp4 (1080p, a chapter per film), .srt, and -preview.mp4 (the
opening and the joins between films, 960x540, small enough for a phone message); the programme's sound before AAC is
<rick_work>/program/program_audio.wav (the ad breaks are cut in from it: dub-ads, final.py insert --sound).

Internal step, one per film (final_mix.py is set up for one project per process):
    python -I program.py bed <project> <clips_dir> <work_dir> <out.wav> <length_s> none|credits|<scene>:<from_s>:<dB>
prints the film's credits time, length and loudness gain as JSON, and writes a music bed at the film's own level
("credits": the film's credits music, <length_s> long; <scene>:<from>:<dB>: held tones of that stretch, at that
active level before the film's loudness gain, like the title beds).
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, FR = "24000/1001", 24000 / 1001
SR, SPF = 48000, 2002                # audio samples per video frame (48000 * 1001 / 24000)
NAME = "aifu-edition-4-films"
FILMS = [("gump", "forrest-gump-aifu-edition", "Forrest Gump"),          # (project, file name, title); clips in
         ("robot", "the-wild-robot-aifu-edition", "The Wild Robot"),    # <clips_root>/<project> (Gump: <clips_root>)
         ("panda", "kung-fu-panda-aifu-edition", "Kung Fu Panda"),
         ("rick", "rick-and-morty-aifu-edition", "Rick and Morty")]
FOOTAGE = ["Forrest Gump (1994), Paramount Pictures",
           "The Wild Robot (2024), DreamWorks Animation / Universal Pictures",
           "Kung Fu Panda (2008), DreamWorks Animation / Paramount Pictures",
           "Rick and Morty, Adult Swim"]
GROUP = ["Maqsudjon", "Mubina", "Jasmina", "Javohir", "Omina", "Jamshid"]
INTRO = 7.0                          # opening card, s: fades in 1.0 s, out 1.2 s
INTRO_BED = "S3:72.0:-32"            # Gump's running theme; -32 dB like the films' title beds
CARD_A_END = 5.7                     # in each film the cast card starts dissolving into the last card this long
                                     # after the credits start (final_mix CARD_A - CARD_X)
HOLD, FADE, GAP = 2.0, 1.5, 1.0      # cast card held this much longer, the last FADE s fading out; black between films
CLOSE, CLOSE_X = 11.5, 0.8           # closing card (with its dissolve in from the last film's cast card), out in 1.5 s


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def read_wav(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, 2).T.copy()


def write_wav(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a",
                    "pcm_f32le", path], input=np.ascontiguousarray(x.T).astype("<f4").tobytes(), check=True)


# ---------------------------------------------------------------- one film's facts and music (own process)
def bed_step(project, clips, work, out, length, spec):
    sys.argv = ["final_mix.py", "none", clips, "/dev/null", work, work, "--project", project]
    sys.path.insert(0, HERE)
    import final_mix as fm
    data = fm.load_data()
    starts, cred, total = fm.timeline(data)
    fd = os.path.join(work, "film")
    raw, fin = read_wav(os.path.join(fd, "film_raw.wav")), read_wav(os.path.join(fd, "film_audio.wav"))
    a, b = int((cred + 1.0) * SR), int((cred + 9.0) * SR)       # the credits: music only, far under the limiter
    g = float(np.sqrt(np.mean(fin[:, a:b] ** 2) / np.mean(raw[:, a:b] ** 2)))
    info = {"cred": cred, "total": total, "starts": starts, "gain_db": round(20 * np.log10(g), 3)}
    if spec == "credits":
        x = fm.music_bed(fm.PROJ["bed"], length)
    elif spec != "none":
        scene, t0, target = spec.split(":")
        x = fm.music_bed((scene, float(t0), 0.0, True), length, fin=1.0, fout=2.0)
        lvl = fm.active_rms_db(x.mean(axis=0))
        x = x * 10 ** ((float(target) - lvl) / 20)
        info["bed_level_db"] = round(lvl, 2)
    if spec != "none":
        write_wav(out, x * g)
    print(json.dumps(info))


def film_facts(project, clips, work, out, length, spec):
    r = run([sys.executable, "-I", os.path.abspath(__file__), "bed", project, clips, work, out, f"{length:.5f}", spec])
    return json.loads(r.strip().splitlines()[-1])


# ---------------------------------------------------------------- cards
def cards(clips, tmp):
    sys.argv = ["build.py", clips, os.path.join(tmp, "_build_tmp"), "/dev/null"]
    os.environ["DUB_PROJECT"] = "gump"
    sys.path.insert(0, HERE)
    import build
    import panda
    import rick
    import robot
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 1920, 1080
    white, gold, soft, grey = (250, 242, 230), (240, 205, 136), (232, 192, 128), (206, 192, 180)

    def bg():
        base, warm = (13, 12, 11), (52, 42, 33)
        im = Image.new("RGB", (W, H), base)
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse([W * 0.12, H * 0.05, W * 0.88, H * 1.0], fill=255)
        return Image.composite(Image.new("RGB", (W, H), warm), im, glow.filter(ImageFilter.GaussianBlur(240))).convert("RGBA")

    def badge(k, box_w, box_h):
        """The film's icon (feather, leaf, peach, portal) drawn large, cropped to what is drawn and fitted in a box, so
        they look the same size side by side."""
        ic = [lambda s: build.feather(s, -14), lambda s: robot.leaf(s, -18), lambda s: panda.peach(s, -18),
              lambda s: rick.portal(s, -18)][k](600)
        ic = ic.crop(ic.getchannel("A").getbbox())
        f = min(box_w / ic.width, box_h / ic.height)
        return ic.resize((round(ic.width * f), round(ic.height * f)), Image.LANCZOS)

    # opening: the programme's title, the films with their icons, the course
    nf = len(FILMS)
    im = bg()
    d = ImageDraw.Draw(im)
    d.text((W / 2, 190), "AIFU Edition", font=build.at(124, 3), fill=white, anchor="ma")
    build.spaced(d, (W / 2, 362), f"{['', '', 'TWO', 'THREE', 'FOUR'][nf]} FILMS, DUBBED IN ENGLISH BY OUR GROUP",
                 build.av(30, 2), gold, 8, anchor_center=True)
    step = 540 if nf <= 3 else 445
    for k, (_, _, title) in enumerate(FILMS):
        x = W / 2 + (k - (nf - 1) / 2) * step
        ic = badge(k, 190, 100)
        im.alpha_composite(ic, (int(x - ic.width / 2), int(545 - ic.height / 2)))
        d.text((x, 630), title, font=build.at(52 if nf <= 3 else 46, 3), fill=white, anchor="ma")
    build.spaced(d, (W / 2, 845), "AIFU  ·  ENGLISH PHILOLOGY  ·  SPEAKING  ·  2026", build.av(28, 2), gold, 6,
                 anchor_center=True)
    opening = os.path.join(tmp, "opening.png")
    im.convert("RGB").save(opening)

    # closing: thanks, the whole group, the footage of all the films, the course
    im = bg()
    d = ImageDraw.Draw(im)
    up = 0 if nf <= 3 else 30          # four footage lines: everything above them a little higher
    for k in range(nf):
        ic = badge(k, 112, 60)
        im.alpha_composite(ic, (int(W / 2 + (k - (nf - 1) / 2) * 150 - ic.width / 2), int(118 - up - ic.height / 2)))
    d.text((W / 2, 196 - up), "Thank you for watching!", font=build.at(84, 3), fill=white, anchor="ma")
    build.spaced(d, (W / 2, 346 - up), "VOICED BY", build.av(30, 2), gold, 9, anchor_center=True)
    d.text((W / 2, 400 - up), "  ·  ".join(GROUP), font=build.at(58 if len(GROUP) <= 5 else 52, 3), fill=white,
           anchor="ma")
    gi = build.ImageFont.truetype(build.GI, 40)
    d.text((W / 2, 526 - up), "Original English parody scripts, written and voiced by our group.", font=gi, fill=soft,
           anchor="ma")
    build.spaced(d, (W / 2, 630 - up), "FILM FOOTAGE" if nf <= 3 else "FOOTAGE", build.av(26, 2), gold, 7,
                 anchor_center=True)
    f = build.av(30, 5)
    for k, line in enumerate(FOOTAGE + ["Used for an educational project only."]):
        d.text((W / 2, 678 - up + 2 * (up > 0) + 46 * k + (14 if k == nf else 0)), line, font=f, fill=grey, anchor="ma")
    build.spaced(d, (W / 2, 926 + up), "AIFU  ·  ENGLISH PHILOLOGY  ·  SPEAKING  ·  2026", build.av(28, 2), gold, 6,
                 anchor_center=True)
    closing = os.path.join(tmp, "closing.png")
    im.convert("RGB").save(closing)
    return opening, closing


# ---------------------------------------------------------------- the programme
def gray_frames(video, ns):
    """Frames ns (in increasing order) of a video as 480x270 grey levels."""
    sel = "+".join(f"eq(n\\,{n})" for n in ns)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"select={sel}", "-fps_mode", "passthrough",
                          "-frames:v", str(len(ns)), "-s", "480x270", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).astype(float).reshape(len(ns), -1)


def lag_of(x, ref, m):
    """How many samples later than x the same sound comes in ref (|lag| <= m); x has m extra samples on each side."""
    n = len(x) + len(ref)
    c = np.fft.irfft(np.fft.rfft(x, n) * np.conj(np.fft.rfft(ref, n)), n)[:2 * m + 1]
    return m - int(np.argmax(c))


def main(out, clips_root, works):
    tmp = os.path.join(works[-1], "program")
    os.makedirs(tmp, exist_ok=True)
    clips = [clips_root if p == "gump" else os.path.join(clips_root, p) for p, _, _ in FILMS]
    last = len(FILMS) - 1
    n_in, hold, gap, n_x = round(INTRO * FR), round(HOLD * FR), round(GAP * FR), round(CLOSE_X * FR)
    n_cl = round(CLOSE * FR)

    # each film: where its cast card is still clean, and its sound up to there (all but the last: held, faded out, a
    # pause; the last: on into the closing card, its credits music made longer)
    facts = [film_facts(p, c, w, "-", 0, "none") for (p, _, _), c, w in zip(FILMS, clips, works)]
    parts, frames, video = [], [], []
    for k, ((p, name, title), w, fx) in enumerate(zip(FILMS, works, facts)):
        n_a = int(np.floor((fx["cred"] + CARD_A_END) * FR)) - 2
        # the last frame kept against the cast card in the middle of its time and the last card
        mid_a, fr, mid_b = gray_frames(os.path.join(out, name + ".mp4"),
                                       [int((fx["cred"] + 3.0) * FR), n_a - 1, int((fx["cred"] + 9.5) * FR)])
        clean, scale = float(np.mean(np.abs(fr - mid_a))), float(np.mean(np.abs(mid_b - mid_a)))
        print(f"{title}: cast card cut at frame {n_a} ({n_a / FR:.3f} s); the last frame kept differs from the cast "
              f"card by {clean:.2f} (the last card differs by {scale:.1f}, 0-255)")
        if clean > 0.1 * scale:
            sys.exit(f"{title}: the cut is not on a clean cast card")
        snd = read_wav(os.path.join(w, "film", "film_audio.wav"))
        if k != last:
            n = n_a + hold
            y = np.zeros((2, (n + gap) * SPF), np.float32)
            y[:, :n * SPF] = snd[:, :n * SPF]
            m = int((FADE + 0.5) * SR)
            y[:, n * SPF - m:n * SPF] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
            frames.append(n + gap)
            video.append(f"trim=end_frame={n_a},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={hold},"
                         f"fade=t=out:st={n / FR - FADE:.4f}:d={FADE},tpad=stop_mode=add:stop={gap}:color=black")
        else:
            n = n_a + n_cl
            length = n / FR - fx["cred"]
            ext_path = os.path.join(tmp, f"{p}_credits_long.wav")
            film_facts(p, clips[k], w, ext_path, length, "credits")
            ext = read_wav(ext_path)
            y = np.zeros((2, n * SPF), np.float32)
            a, b, m = int((fx["cred"] + 1.0) * SR), int((fx["cred"] + 8.0) * SR), int(0.05 * SR)
            i_c = int(round(fx["cred"] * SR))
            # the film's limiter delays its sound a few ms: put the longer music exactly where the film's own is
            lag = lag_of(ext[:, a - i_c - m:b - i_c + m].mean(axis=0), snd[:, a:b].mean(axis=0), m)
            i_c += lag
            seg = ext[:, :len(y[0]) - i_c]
            y[:, i_c:i_c + seg.shape[1]] = seg
            i_x, n_xf = int((fx["cred"] + 0.8) * SR), int(0.3 * SR)        # after the last scene's sound has ended
            res = 10 * np.log10(np.mean((snd[:, a:b] - y[:, a:b]) ** 2) / np.mean(snd[:, a:b] ** 2) + 1e-20)
            w_ = np.linspace(0, 1, n_xf)
            y[:, :i_x] = snd[:, :i_x]
            y[:, i_x:i_x + n_xf] = snd[:, i_x:i_x + n_xf] * (1 - w_) + y[:, i_x:i_x + n_xf] * w_
            print(f"{title}: credits music made {length:.2f} s long, {lag} samples later; it differs from the film's "
                  f"own by {res:.0f} dB")
            if res > -30:
                sys.exit(f"{title}: the longer credits music does not match the film's")
            frames.append(n)
            video.append(f"trim=end_frame={n_a},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={n_x}")
            last_cut = n_a
        parts.append(y)

    # opening card and its music
    bed_path = os.path.join(tmp, "opening_bed.wav")
    film_facts("gump", clips[0], works[0], bed_path, n_in / FR, INTRO_BED)
    bed = read_wav(bed_path)
    intro = np.zeros((2, n_in * SPF), np.float32)
    intro[:, :min(bed.shape[1], intro.shape[1])] = bed[:, :intro.shape[1]]
    sound = np.concatenate([intro] + parts, axis=1)
    audio = os.path.join(tmp, "program_audio.wav")
    write_wav(audio, sound)
    total_frames = n_in + sum(frames)
    total = total_frames / FR
    js = subprocess.run(["ffmpeg", "-hide_banner", "-i", audio, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(js[js.rindex("{"):js.rindex("}") + 1])
    print(f"sound: {total:.2f} s, {m['input_i']} LUFS, true peak {m['input_tp']} dBTP")

    opening, closing = cards(clips[0], tmp)
    starts = [n_in / FR]
    for f in frames[:-1]:
        starts.append(starts[-1] + f / FR)

    # chapters and subtitles of the whole programme
    chap = [";FFMETADATA1"]
    close_at = (n_in + sum(frames[:-1]) + last_cut) / FR       # the closing card starts dissolving in here
    bounds = [0.0] + starts + [close_at + CLOSE_X, total]
    for title, t0, t1 in zip(["AIFU Edition"] + [f[2] for f in FILMS] + ["Thank you"], bounds, bounds[1:]):
        chap += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t0 * 1000)}", f"END={int(t1 * 1000)}", f"title={title}"]
    chapters = os.path.join(tmp, "chapters.txt")
    open(chapters, "w").write("\n".join(chap) + "\n")
    ts = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + int(x[6:8]) + int(x[9:12]) / 1000
    def fmt(t):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    srt, i = [], 0
    for (_, name, _), t0 in zip(FILMS, starts):
        for blk in open(os.path.join(out, name + ".srt"), encoding="utf-8").read().strip().split("\n\n"):
            ln = blk.strip().split("\n")
            a, b = re.match(r"(\S+) --> (\S+)", ln[1]).groups()
            i += 1
            srt += [str(i), f"{fmt(ts(a) + t0)} --> {fmt(ts(b) + t0)}", *ln[2:], ""]
    open(os.path.join(out, NAME + ".srt"), "w", encoding="utf-8").write("\n".join(srt))
    print(f"{i} subtitles; films start at {[round(s, 3) for s in starts]}; programme {total:.2f} s")

    nf = len(FILMS)            # inputs: opening 0, films 1..nf, closing nf+1, sound nf+2, chapters nf+3

    def graph():
        g = [f"[0:v]fps={FPS},format=yuv420p,setsar=1,trim=end_frame={n_in},setpts=PTS-STARTPTS,"
             f"fade=t=in:st=0:d=1.0,fade=t=out:st={n_in / FR - 1.2:.4f}:d=1.2,settb=1001/24000[v0]"]
        for k in range(nf):
            g.append(f"[{k + 1}:v]format=yuv420p,setsar=1,{video[k]},settb=1001/24000[v{k + 1}]")
        g.append(f"[{nf + 1}:v]fps={FPS},format=yuv420p,setsar=1,trim=end_frame={n_cl},setpts=PTS-STARTPTS,"
                 f"fade=t=out:st={n_cl / FR - 1.5:.4f}:d=1.5,settb=1001/24000[cl]")
        g.append(f"[v{nf}][cl]xfade=transition=fade:duration={n_x / FR:.5f}:offset={last_cut / FR:.5f}[vlx]")
        g.append("".join(f"[v{k}]" for k in range(nf)) + f"[vlx]concat=n={nf + 1}:v=1:a=0,format=yuv420p[vout]")
        return ";".join(g)

    procs = []
    for suffix in ("", "-subtitles"):
        ins = ["-loop", "1", "-framerate", FPS, "-t", f"{INTRO + 1:.1f}", "-i", opening]
        ins += sum((["-i", os.path.join(out, name + suffix + ".mp4")] for _, name, _ in FILMS), [])
        ins += ["-loop", "1", "-framerate", FPS, "-t", f"{CLOSE + 1:.1f}", "-i", closing, "-i", audio, "-i", chapters]
        dst = os.path.join(out, NAME + suffix + ".mp4")
        cmd = ["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", graph(), "-map", "[vout]", "-map", f"{nf + 2}:a",
               "-map_chapters", str(nf + 3), "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-tune", "film",
               "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", FPS, "-g", "48", "-c:a", "aac", "-b:a", "256k",
               "-ar", str(SR), "-movflags", "+faststart", "-frames:v", str(total_frames), "-t", f"{total:.4f}",
               "-metadata", f"title=AIFU Edition: {['', '', 'Two', 'Three', 'Four'][nf]} Films", dst + ".part.mp4"]
        procs.append((subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True), dst))
    for pr, dst in procs:
        err = pr.communicate()[1]
        if pr.returncode:
            sys.exit(f"ffmpeg failed for {dst}: {err[-2000:]}")
        os.replace(dst + ".part.mp4", dst)
        print(dst, f"{os.path.getsize(dst) / 2**20:.1f} MiB")

    # preview for a phone: the opening and every join, 960x540
    src = os.path.join(out, NAME + "-subtitles.mp4")
    ends = [s + f / FR for s, f in zip(starts, frames)]
    cuts = [(0.0, starts[0] + 16)] + [(ends[k] - 10, starts[k + 1] + 13) for k in range(nf - 1)] + [(close_at - 6, total)]
    n = len(cuts)
    g = ["[0:v]split=" + str(n) + "".join(f"[sv{k}]" for k in range(n)),
         "[0:a]asplit=" + str(n) + "".join(f"[sa{k}]" for k in range(n))]
    for k, (a, b) in enumerate(cuts):
        d = b - a
        g.append(f"[sv{k}]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS,scale=960:540:flags=lanczos,"
                 f"fade=t=in:st=0:d=0.3,fade=t=out:st={d - 0.3:.3f}:d=0.3[pv{k}]")
        g.append(f"[sa{k}]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.3,"
                 f"afade=t=out:st={d - 0.3:.3f}:d=0.3[pa{k}]")
    g.append("".join(f"[pv{k}][pa{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=1[pv][pa]")
    dst = os.path.join(out, NAME + "-preview.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", ";".join(g), "-map", "[pv]", "-map", "[pa]",
         "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-maxrate", "1800k", "-bufsize", "3600k",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", dst])
    print(dst, f"{os.path.getsize(dst) / 2**20:.1f} MiB, {sum(b - a for a, b in cuts):.0f} s")


if __name__ == "__main__":
    if sys.argv[1] == "bed":
        bed_step(*sys.argv[2:6], float(sys.argv[6]), sys.argv[7])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3:3 + len(FILMS)])
