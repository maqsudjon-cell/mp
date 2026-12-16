"""The finished AIFU Edition film of one dub project (gump, robot, panda or rick): its scenes at 1080p as one film, the
film's own music and effects with the original dialogue taken out, and the group's approved takes cleaned, levelled
and lined up with the lips. Opening title, end credits, and two copies: with and without English subtitles.

Usage: python -I final_mix.py <stage> <clips_dir> <takes_dir> <work_dir> <out_dir> [--project gump|robot|panda|rick]
                              [--model <onnx>]
(clips_dir is clips/ for gump, clips/robot/, clips/panda/ and clips/rick/ for the others; use one work_dir per project)
Stages, each cached in <work_dir> (delete a file there to redo that piece); "all" runs them in this order:
  scenes    1080p picture (1920x816; rick's full 16:9 frames 1920x1080) and original audio of every scene: the same
            edit as the studio's scene videos, so the takes' times (vt0) hold
  separate  the original dialogue taken out of each scene's audio (separate.py, needs --model)
  voices    every take cleaned (denoise, de-ess, compress), matched in tone between people, set to the original
            dialogue's level, cut into its spans, each span started where the actor's speech starts and fitted to
            its length (rubberband); report: <work_dir>/voices.json
  mix       music and effects ducked under our voices (deeper where they would cover the words), plus the voices:
            one stereo mix per scene
  film      title, scenes, credits; <out_dir>/<name>{,-subtitles}.mp4, .srt, and a phone copy (name in PROJECTS)
<takes_dir> holds <take line>.wav (the newest approved take of each line; R1.01, P1.01, M1.01 or 1.01 as named)
and takes.json ({take line: take row of /api/takes}; vt0 = scene time of the take's first sample): pull_takes.py. Line texts and spans
come from the project's dub/data*.js.
"""
import difflib, json, math, os, re, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
STAGE, CLIPS, TAKES, WORK, OUT = sys.argv[1:6]
MODEL = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else None
PROJECT = sys.argv[sys.argv.index("--project") + 1] if "--project" in sys.argv else "gump"
os.environ["DUB_PROJECT"] = PROJECT          # build.py takes ROLE, SCENES, TEXT from robot.py / panda.py
os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
_argv = sys.argv
sys.argv = ["build.py", CLIPS, os.path.join(WORK, "_build_tmp"), "/dev/null"]
import build  # noqa: E402  (SCENES, seg_video, seg_layout, events, fonts, feather)
sys.argv = _argv

FPS = build.FPS
SR = 48000
# data file, output name, footage credit, x264 tune; title: "over" the first shot (its opening is quiet) or a "card"
# of its own before it (dialogue starts at once); beds: the film's own music under the title card and the credits
# (scene, from s, dB, held tones only?), taken where the music is steady and the original has no dialogue over it
# (whisper hears nothing there in the music stem); the dB bring them to about -32 dB (title) and -34 dB (credits)
# before the film is brought to -16 LUFS, under our voices at -27 dB. Robot: the language-learning montage under
# the title, Roz rising in front of the animals under the credits. Panda: one steady cue of P1 under both.
# pic: the picture's size in the 1920x1080 frame: the films are 2.35:1 (1920x816, subtitles in the black bar below);
# Rick and Morty's clips are full 16:9 frames, so its picture fills the frame and the subtitles sit over it.
# order: the voice cast in the story's order (by each person's first role) rather than the page's.
# Rick and Morty's scenes have no score (dialogue scenes of a TV show: the music stem is room tone and a ringtone), so
# its beds are "pad": a quiet chord pad made here (pad_take), the same one under the title card and the credits.
# bleeps: (scene, from s, to s, Hz) a censor bleep of the original (a pure tone over a swear word) is taken out of the
# music and effects there; our lines at those places have no such word (M1 1.06, M3 3.48).
PROJECTS = {
    "gump": dict(data="data.js", name="forrest-gump-aifu-edition", tune="film", title="over",
                 open_bed=None, bed=("S3", 58.0, -4.0, True),
                 footage="Film footage: Forrest Gump (1994), Paramount Pictures."),
    "robot": dict(data="data-robot.js", name="the-wild-robot-aifu-edition", tune="animation", title="card",
                  open_bed=("R1", 52.0, 4.9, True), bed=("R1", 123.0, -12.4, True),
                  footage="Film footage: The Wild Robot (2024), DreamWorks Animation / Universal Pictures."),
    "panda": dict(data="data-panda.js", name="kung-fu-panda-aifu-edition", tune="animation", title="card",
                  open_bed=("P1", 113.5, 3.6, True), bed=("P1", 111.0, -2.4, True),
                  footage="Film footage: Kung Fu Panda (2008), DreamWorks Animation / Paramount Pictures."),
    "rick": dict(data="data-rick.js", name="rick-and-morty-aifu-edition", tune="animation", title="card",
                 open_bed=("pad", 0.0, -9.2, False), bed=("pad", 0.0, -11.6, False),
                 bleeps=[("M1", 21.15, 21.50, 1000), ("M3", 185.30, 185.70, 1000)],
                 pic=(1920, 1080), order=["R", "MO", "B", "S", "J"],
                 footage="Series footage: Rick and Morty, Adult Swim."),
}
PROJ = PROJECTS[PROJECT]
NAME = PROJ["name"]
PW, PH = PROJ.get("pic", (1920, 816))      # picture
FW, FH = 1920, 1080                         # frame
BAR = (FH - PH) // 2                        # black bar above and below the picture; subtitles go in the lower one
# subtitles: the strip they are drawn in, and where it sits: in the lower bar, or over the picture's bottom (the text
# outlined, its last line about 70 px above the frame's edge)
SUB_H, SUB_Y = (BAR, FH - BAR) if BAR else (220, FH - 220 - 46)


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        print("FAILED:", " ".join(cmd)[:400]); print(r.stderr[-3000:]); sys.exit(1)
    return r.stderr


def load_data():
    src = open(os.path.join(HERE, "..", "..", "dub", PROJ["data"]), encoding="utf-8").read()
    key = f"DUB_PROJECTS.{PROJECT} = "
    data = json.loads(src[src.index(key) + len(key): src.rstrip().rindex(";")])
    for sc, bsc in zip(data["scenes"], build.SCENES):       # same scenes, same order, same lengths
        assert abs(sc["length"] - build.events(bsc)[1]) < 0.05, sc["key"]
        sc["fin"], sc["fout"] = bsc["fin"], bsc["fout"]
    return data


def read_audio(path, ch=1, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(ch), "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype="<f4").astype(np.float32)
    return x if ch == 1 else x.reshape(-1, ch).T.copy()


def write_audio(path, x, sr=SR):
    x = np.atleast_2d(np.asarray(x, dtype=np.float32))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", str(x.shape[0]), "-i", "-",
                    "-c:a", "pcm_f32le", path], input=np.ascontiguousarray(x.T).astype("<f4").tobytes(), check=True)


def fit(x, n):
    """Cut or zero-pad the last axis to n samples."""
    if x.shape[-1] >= n:
        return x[..., :n]
    pad = [(0, 0)] * (x.ndim - 1) + [(0, n - x.shape[-1])]
    return np.pad(x, pad)


# ---------------------------------------------------------------- scenes, separate
def scene_graph(sc, length):
    """Same edit as web_export.graph (and so the same timeline as the takes' vt0), at 1920x816."""
    xf = sc.get("xfade", [0.0] * len(sc["segs"]))
    tail = build.pic_filter(sc, PW, PH)
    p = []
    for i, (a, b) in enumerate(sc["segs"]):
        p += build.seg_video(sc, i, tail)
        p.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,aresample={SR}[a{i}]")
    starts, _ = build.seg_layout(sc)
    cv, ca = "v0", "a0"
    for i in range(1, len(sc["segs"])):
        if xf[i] > 0:
            p.append(f"[{cv}][v{i}]xfade=transition=fade:duration={xf[i]}:offset={starts[i]:.3f}[vj{i}]")
            p.append(f"[{ca}][a{i}]acrossfade=d={xf[i]}[aj{i}]")
        else:
            p.append(f"[{ca}]afade=t=out:st={starts[i]-0.15:.3f}:d=0.15[ao{i}]")
            p.append(f"[a{i}]afade=t=in:st=0:d=0.15[ai{i}]")
            p.append(f"[{cv}][ao{i}][v{i}][ai{i}]concat=n=2:v=1:a=1[vc{i}][aj{i}]")
            p.append(f"[vc{i}]settb=1001/24000[vj{i}]")
        cv, ca = f"vj{i}", f"aj{i}"
    fin, fout = sc["fin"], sc["fout"]
    # tpad: a source whose picture stops a frame or two before its sound (R2) still fills the scene, so the scenes
    # after it keep their place against the sound
    p.append(f"[{cv}]tpad=stop_mode=clone:stop_duration=0.25,fade=t=in:st=0:d={fin},"
             f"fade=t=out:st={length-fout:.3f}:d={fout},format=yuv420p[vout]")
    p.append(f"[{ca}]afade=t=in:st=0:d={fin},afade=t=out:st={length-fout:.3f}:d={fout}[aout]")
    return ";".join(p)


def scene_list():
    return [(f"{build.TEXT['vid']}{idx}", sc, build.events(sc)[1]) for idx, sc in enumerate(build.SCENES, 1)]


def stage_scenes():
    for name, sc, length in scene_list():
        pic, orig = os.path.join(WORK, f"{name}_pic.mkv"), os.path.join(WORK, f"{name}_orig.wav")
        if os.path.exists(pic) and os.path.exists(orig):
            continue
        run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(CLIPS, sc["src"]),
             "-filter_complex", scene_graph(sc, length), "-map", "[vout]", "-t", f"{length:.3f}",
             "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "film", "-pix_fmt", "yuv420p", "-r", FPS,
             pic + ".part.mkv", "-map", "[aout]", "-t", f"{length:.3f}", "-c:a", "pcm_f32le", "-ar", str(SR), "-ac", "2",
             orig + ".part.wav"])
        os.replace(pic + ".part.mkv", pic)
        os.replace(orig + ".part.wav", orig)
        print(name, f"{length:.2f}s rendered")


def stage_separate():
    """Two passes: the model runs again on the first pass's music, which takes out most of what it left of the voices
    (whisper still read some narration in the first pass's music of S4); <name>_me.wav is the music and effects used."""
    for name, sc, length in scene_list():
        for src, music, voice in ((f"{name}_orig.wav", f"{name}_music.wav", f"{name}_dialogue.wav"),
                                  (f"{name}_music.wav", f"{name}_me.wav", f"{name}_dialogue2.wav")):
            music = os.path.join(WORK, music)
            if os.path.exists(music):
                continue
            assert MODEL, "--model <UVR-MDX-NET-Voc_FT.onnx> is needed for this stage"
            r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "separate.py"), MODEL, os.path.join(WORK, src),
                                music + ".part.wav", os.path.join(WORK, voice)], capture_output=True, text=True)
            if r.returncode:
                print(r.stderr[-3000:]); sys.exit(1)
            os.replace(music + ".part.wav", music)
            print(name, os.path.basename(music), r.stdout.strip().rsplit(":", 1)[-1])


# ---------------------------------------------------------------- voices
LOW_VOICES = {"Maqsudjon", "Javohir", "Jamshid"}   # median pitch of their takes 130-170 Hz; the others' 245-280 Hz
BANDS = [125, 250, 500, 1000, 2000, 4000, 8000]
REF_DB = -20.0           # speech level every take is first brought to
VOICE_LIFT_DB = 1.0      # our lines sit this much above the original dialogue's level in the same place
LEVEL_SPREAD = 4.0       # a line follows the original's loud/quiet up to this far from the scene's middle
PRE_M, POST_M = 0.06, 0.12   # kept before a piece's first sound and after its last
STRETCH = (0.83, 1.18)   # on-screen pieces are fitted to the actor's speaking time within these factors
SQUEEZE_MIN = 0.80       # a piece running into the next one may be shortened down to this
MAX_SHIFT = 0.4          # ... and the next one may then start this much after the actor
MAX_SHIFT_VO = 0.8       # (an off-screen one this much: no lips to follow)


def env_db(x, hop=0.005, win=0.02):
    """RMS level (dB) of <win> s windows every <hop> s; window k starts at k*hop."""
    n, h = int(SR * win), int(SR * hop)
    if len(x) < n:
        return np.full(1, -120.0)
    c = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    st = np.arange(0, len(x) - n + 1, h)
    return 10 * np.log10(np.maximum((c[st + n] - c[st]) / n, 0) + 1e-12)


def active_rms_db(y):
    """Speech level: mean power of the 30 ms windows within 20 dB of the loudest."""
    e = env_db(y, hop=0.01, win=0.03)
    act = e[e > np.percentile(e, 97) - 20]
    return float(10 * np.log10(np.mean(10 ** (act / 10)))) if len(act) else -120.0


def lag_of(a, b):
    """Samples by which b lags a (b[n] ~ a[n - lag])."""
    n = min(len(a), len(b))
    c = np.fft.irfft(np.fft.rfft(a[:n], 2 * n) * np.conj(np.fft.rfft(b[:n], 2 * n)))
    k = int(np.argmax(np.abs(c)))
    return -(k - 2 * n if k > n else k)


def norm_word(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'").replace("‘", "'"))


def noise_window(e, k=60):
    """Start frame and level of the quietest k frames (10 ms each) that hold no digital silence."""
    if len(e) < k:
        return None, None
    cs = np.convolve(e, np.ones(k) / k, mode="valid")
    ok = np.convolve((e > -90).astype(float), np.ones(k), mode="valid") >= k - 0.5
    if not ok.any():
        return None, None
    cs = np.where(ok, cs, np.inf)
    q0 = int(np.argmin(cs))
    return q0, float(cs[q0])


def clean_take(x, tmp):
    """High-pass, denoise with a profile learnt from the take's own quietest 0.6 s, de-ess, compress.
    The take is first brought to a working level; returns (cleaned, info)."""
    e = env_db(x, hop=0.01, win=0.01)
    loud = e[e > e.max() - 40]          # speech, not the silence around it (a short line in a long take)
    speech = float(np.percentile(loud if len(loud) else e, 95))
    q0, noise = noise_window(e)
    gain = -14.0 - speech
    xg = (x * 10 ** (gain / 20)).astype(np.float32)
    den = q0 is not None and noise + gain > -72
    lead = int(0.6 * SR) if den else 0
    src = np.concatenate([xg[q0 * 480:q0 * 480 + lead], xg]) if den else xg
    af = ["highpass=f=80:poles=2"]
    if den:     # the quiet piece is played first, so the profile is ready before any speech; nf = measured floor
        nf = int(round(min(-20, max(-80, noise + gain))))
        af += ["asendcmd=c='0.0 afftdn sn start; 0.58 afftdn sn stop'", f"afftdn=nr=18:nf={nf}:tn=0"]
    af += ["deesser=i=0.35:m=0.5:f=0.5", "acompressor=threshold=-24dB:ratio=2:attack=8:release=160:knee=4"]
    write_audio(tmp + "_in.wav", src)
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp + "_in.wav", "-af", ",".join(af), "-c:a", "pcm_f32le", tmp + "_out.wav"])
    y = read_audio(tmp + "_out.wav")[lead:]
    lag = lag_of(xg, y[:len(xg)])
    if 0 < lag < SR // 10:
        y = y[lag:]
    y = fit(y, len(xg))
    return y.astype(np.float32), {"speech_db": round(speech, 1), "noise_db": None if noise is None else round(noise, 1),
                                  "gain_db": round(gain, 1), "denoised": bool(den), "lag": int(lag)}


def ltas(y):
    n = 2048
    fr = np.lib.stride_tricks.sliding_window_view(y, n)[::n // 2]
    lv = 10 * np.log10(np.mean(fr.astype(np.float64) ** 2, axis=1) + 1e-12)
    fr = fr[lv > np.percentile(lv, 95) - 14] * np.hanning(n)
    sp = np.mean(np.abs(np.fft.rfft(fr, axis=1)) ** 2, axis=0)
    f = np.fft.rfftfreq(n, 1 / SR)
    v = np.array([10 * np.log10(sp[(f >= b / 1.414) & (f < b * 1.414)].sum() + 1e-12) for b in BANDS])
    return v - v.mean()


def eq_curves(spectra):
    """Per-person tone correction (dB at BANDS): 60 % of the way to the group's average spectrum (below 400 Hz, to
    the average of the voices in the same range, so the low voices keep their low end), at most 6 dB."""
    mean = {p: np.mean(v, axis=0) for p, v in spectra.items()}
    group = np.mean(list(mean.values()), axis=0)
    out = {}
    for p, m in mean.items():
        target = group.copy()
        target[:2] = np.mean([mean[q] for q in mean if (q in LOW_VOICES) == (p in LOW_VOICES)], axis=0)[:2]
        out[p] = np.clip(0.6 * (target - m), -6, 6)
    return out


def apply_eq(y, gains_db):
    """Zero-phase EQ: a smooth curve through the band gains (log frequency), flat outside, back to 0 dB at 20 kHz."""
    n = 1 << int(np.ceil(np.log2(len(y) + SR)))
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.interp(np.log2(np.clip(f, 20, None)), np.log2(BANDS), gains_db)
    g = np.where(f > 14000, g * np.clip((20000 - f) / 6000, 0, 1), g)
    pad = SR // 2
    z = np.fft.irfft(np.fft.rfft(np.concatenate([np.zeros(pad), y, np.zeros(n - len(y) - pad)])) * 10 ** (g / 20), n)
    return z[pad:pad + len(y)].astype(np.float32)


_WHISPER = []


def whisper_words(y, prompt, tmp):
    if not _WHISPER:
        from faster_whisper import WhisperModel
        _WHISPER.append(WhisperModel("small.en", device="cpu", compute_type="int8"))
    write_audio(tmp + "_w.wav", y)
    y16 = read_audio(tmp + "_w.wav", sr=16000)

    def hear(z, t0):
        segs, _ = _WHISPER[0].transcribe(z, language="en", word_timestamps=True, initial_prompt=prompt,
                                         vad_filter=False, condition_on_previous_text=False, beam_size=5)
        return [(norm_word(w.word), round(float(w.start) + t0, 3), round(float(w.end) + t0, 3),
                 round(float(w.probability), 3)) for s in segs for w in (s.words or []) if norm_word(w.word)]
    words = hear(y16, 0.0)
    # now and then whisper's times break down: one word stretched over seconds (M3.26: "you" from 0 to 5.9 s, the
    # first half of the line not heard at all). Then the take is heard again from just before its speech.
    if any(w[2] - w[1] > 2.0 for w in words):
        h = 160                                         # 10 ms; level over 0.1 s, so a click does not count
        p = np.convolve(np.mean(y16[:len(y16) // h * h].reshape(-1, h) ** 2, axis=1), np.ones(10) / 10, mode="same")
        e = 10 * np.log10(p + 1e-12)
        t0 = max(int(np.argmax(e > e.max() - 30)) * h / 16000 - 0.3, 0.0)
        again = hear(y16[int(t0 * 16000):], t0)
        if not any(w[2] - w[1] > 2.0 for w in again) and len(again) >= len(words) - 1:
            words = again
    return words


def heard_words(words):
    """Whisper's words of a take without the copies it sometimes stacks on one instant (P3.30: "nope" 112 times)."""
    out = []
    for w in words:
        if out and w[0] == out[-1][0] and abs(w[1] - out[-1][1]) < 0.005 and w[2] - w[1] < 0.02:
            continue
        out.append(tuple(w))
    return out


def match_key(w):
    """Words compared with held letters made single: "Aaaah" and "aaah", "Byeee" and "bye" match."""
    return re.sub(r"(.)\1+", r"\1", w)


def chunk_times(words, spans):
    """Take-relative start/end of the words of each span (None when none of them was heard). The script's words are
    split at hyphens too ("Uh-oh", "Wi-Fi"), as whisper writes them."""
    exp = [(match_key(norm_word(w)), ci) for ci, sp in enumerate(spans) for w in re.split(r"[\s\-–—]+", sp["t"])
           if norm_word(w)]
    sm = difflib.SequenceMatcher(a=[w for w, _ in exp], b=[match_key(w[0]) for w in words], autojunk=False)
    m = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                m[i1 + k] = j1 + k
    res = []
    for ci in range(len(spans)):
        idx = [m[i] for i, (_, c) in enumerate(exp) if c == ci and i in m]
        first = next(i for i, (_, c) in enumerate(exp) if c == ci) if any(c == ci for _, c in exp) else None
        mine = [i for i, (_, c) in enumerate(exp) if c == ci]
        got = [i for i in mine if i in m]
        res.append({"a": words[min(idx)][1] if idx else None, "b": words[max(idx)][2] if idx else None,
                    "a_end": words[min(idx)][2] if idx else None, "b_start": words[max(idx)][1] if idx else None,
                    "heard": len(idx), "words": len(mine), "first_heard": first in m,
                    "lead": (got[0] - mine[0]) if got else 0, "trail": (mine[-1] - got[-1]) if got else 0})
    return res


def run_edge(on, k, step, limit, g):
    """From loud frame k, walk over loud frames joined by gaps shorter than g frames, towards limit."""
    while True:
        if step < 0:
            lo = max(limit, k - g)
            js = np.where(on[lo:k])[0]
            if not len(js):
                return k
            k = lo + int(js[0])
        else:
            hi = min(limit, k + g)
            js = np.where(on[k + 1:hi + 1])[0]
            if not len(js):
                return k
            k = k + 1 + int(js[-1])


def refine(e, thr, thr_hi, a, b, lo, hi, first_heard=True, a_end=None, b_start=None, lead=0, trail=0,
           hop=0.005, win=0.02):
    """Speech start and end of a chunk whose words whisper put at a..b: the first and last strong frame (thr_hi) from
    a - 0.15 to b + 0.3, widened over soft sound (thr) joined by gaps under 70 ms; all inside [lo, hi]. Whisper often
    starts the first word early (on a breath or a click), so a itself is not trusted. When the chunk's first word was
    not heard, strong sound up to 0.8 s before, with less than 0.35 s of quiet in between, is taken in too; when
    <lead> words before the first heard one (or <trail> after the last) were not heard, strong sound up to
    0.8 + 0.5 s a word away, with gaps under 1 s, is taken in (R1.03: "Here's a sticker" was said, whisper missed it)."""
    on, strong = e >= thr, e >= thr_hi
    idx = lambda t: int(np.clip(round(t / hop), 0, len(e) - 1))
    g = int(0.07 / hop)
    k0, k1 = idx(max(lo, a - 0.15)), idx(min(hi, b + 0.30))
    ks = np.where(strong[k0:k1 + 1])[0]
    if not len(ks):
        return a, b
    first, last = k0 + int(ks[0]), k0 + int(ks[-1])
    # a soft first or last word (no strong frame inside it) must not be cut: then anchor on any sound in it
    if a_end is not None and first * hop > a_end:
        kk = np.where(on[idx(max(lo, a - 0.05)):idx(min(hi, a_end)) + 1])[0]
        first = idx(max(lo, a - 0.05)) + int(kk[0]) if len(kk) else first
    if b_start is not None and last * hop < b_start:
        kk = np.where(on[idx(max(lo, b_start)):idx(min(hi, b + 0.05)) + 1])[0]
        last = idx(max(lo, b_start)) + int(kk[-1]) if len(kk) else last
    ka = run_edge(on, first, -1, idx(max(lo, a - 0.6)), g)
    if ka == idx(max(lo, a - 0.6)) and ka > idx(lo) and on[ka - 1]:     # still sounding there: the same breath
        ka = run_edge(on, ka, -1, idx(lo), g)
    if not first_heard:
        ka = run_edge(on, ka, -1, idx(max(lo, a - 0.8)), int(0.35 / hop))
    if lead:
        ka = run_edge(strong, ka, -1, idx(max(lo, a - 0.8 - 0.5 * lead)), int(1.0 / hop))
        ka = run_edge(on, ka, -1, idx(max(lo, ka * hop - 0.3)), g)
    a2 = ka * hop
    kb = run_edge(on, last, 1, idx(min(hi, b + 0.6)), g)
    if kb == idx(min(hi, b + 0.6)) and kb < idx(hi) and on[kb + 1]:
        kb = run_edge(on, kb, 1, idx(hi), g)
    if trail:
        kb = run_edge(strong, kb, 1, idx(min(hi, b + 0.8 + 0.5 * trail)), int(1.0 / hop))
        kb = run_edge(on, kb, 1, idx(min(hi, kb * hop + 0.3)), g)
    b2 = kb * hop + win
    a2, b2 = max(lo, a2), min(hi, b2)
    return (a2, b2) if b2 > a2 + 0.05 else (a, b)


def speech_bursts(e, thr_hi, gap=0.35, min_len=0.1, hop=0.005, win=0.02):
    """Runs of strong frames joined over gaps up to <gap> s and at least <min_len> s long: [(start s, end s)]."""
    runs = []
    for k in np.where(e >= thr_hi)[0]:
        if runs and (k - runs[-1][1]) * hop <= gap:
            runs[-1][1] = k
        else:
            runs.append([k, k])
    return [(k0 * hop, k1 * hop + win) for k0, k1 in runs if (k1 - k0) * hop + win >= min_len]


def check_cuts(e, thr_hi, ab, cuts, hop=0.005):
    """Strong sound outside every piece, as (start s, s left out) per burst of 0.12 s or more with 0.1 s or more out
    (a word lost?), and the chunks whose cut holds no strong sound at all (cut in the wrong place)."""
    inside, empty = np.zeros(len(e), bool), []
    for ci, (a, b) in enumerate(ab):
        a0, b0 = max(cuts[ci], a - PRE_M), min(cuts[ci + 1], b + POST_M)
        inside[int(a0 / hop):int(b0 / hop) + 1] = True
        if not (e[int(a / hop):int(b / hop) + 1] >= thr_hi).any():
            empty.append(ci)
    left = []
    for s0, s1 in speech_bursts(e, thr_hi, gap=0.1, min_len=0.12):
        if s1 < 1.0:            # the click of starting the take (every line has 3 s of lead-in)
            continue
        out = float((~inside[int(s0 / hop):int(s1 / hop)]).sum()) * hop
        if out >= 0.1:
            left.append((round(s0, 2), round(out, 2)))
    return left, empty


def squeeze_pauses(piece, pre, speech, thr, excess, min_pause=0.32, keep=0.2, hop=0.005, win=0.02):
    """Shorten quiet stretches longer than min_pause inside the speech (longest first, each down to keep seconds,
    10 ms cross-fades) until excess seconds are gone. Returns (piece, seconds removed)."""
    e = env_db(piece, hop, win)
    quiet = np.concatenate([[False], e < thr, [False]])
    d = np.diff(quiet.astype(int))
    runs = [(k0 * hop + win / 2, (k1 - 1) * hop + win / 2) for k0, k1 in zip(np.where(d == 1)[0], np.where(d == -1)[0])]
    runs = [r for r in runs if r[0] > pre + 0.05 and r[1] < pre + speech - 0.05 and r[1] - r[0] >= min_pause]
    cuts, left = [], excess
    for r0, r1 in sorted(runs, key=lambda r: r[0] - r[1]):
        if left <= 0.01:
            break
        take = min((r1 - r0) - keep, left)
        mid = (r0 + r1) / 2
        cuts.append((mid - take / 2, mid + take / 2))
        left -= take
    if not cuts:
        return piece, 0.0
    cuts.sort()
    xf = int(0.01 * SR)
    res = piece[:int(cuts[0][0] * SR)].copy()
    for k, (c0, c1) in enumerate(cuts):
        seg = piece[int(c1 * SR):int(cuts[k + 1][0] * SR) if k + 1 < len(cuts) else len(piece)].copy()
        m = min(xf, len(res), len(seg))
        w = np.linspace(0, 1, m)
        res[len(res) - m:] = res[len(res) - m:] * (1 - w) + seg[:m] * w
        res = np.concatenate([res, seg[m:]])
    return res.astype(np.float32), (len(piece) - len(res)) / SR


def quietest(e, t0, t1, hop=0.005, win=0.02, smooth=0.1, level=False):
    """The middle of the pause between t0 and t1: the quietest <smooth> s stretch there, widened while the stretches
    stay within 10 dB of it (a pause beats a short gap inside a phrase: P3.10 of the panda, where the stop in "and
    total" is quieter for 30 ms than the pause before it). With level, also the quietest stretch's level (dB)."""
    t = np.arange(len(e)) * hop + win / 2
    k = np.where((t >= t0) & (t <= t1))[0]
    if not len(k):
        return ((t0 + t1) / 2, 0.0) if level else (t0 + t1) / 2
    m = max(1, int(round(smooth / hop)))
    es = 10 * np.log10(np.convolve(10 ** (e / 10), np.ones(m) / m, mode="same") + 1e-12)
    j = k[np.argmin(es[k])]
    if es[j] > np.median(es[k]) - 6:     # no pause, the words run on: the quietest frame near the middle
        c = k[np.abs(k - k[len(k) // 2]) <= m // 2]
        c = c[np.argmin(e[c])]
    else:
        lim, lo, hi = es[j] + 10, j, j
        while lo > k[0] and es[lo - 1] <= lim:
            lo -= 1
        while hi < k[-1] and es[hi + 1] <= lim:
            hi += 1
        c = (lo + hi) // 2
        if e[c] > lim:                   # a short sound in the middle of the pause: its quietest frame near there
            near = k[np.abs(k - c) <= m // 2]
            c = near[np.argmin(e[near])]
    return (float(t[c]), float(es[j])) if level else float(t[c])


def join_cut(e, b0, a1):
    """Where to cut between two chunks of a take: the quietest point between whisper's end of one and start of the
    next. Where whisper runs them together, its last word often runs on over the pause (P3.10 "flashcards",
    P3.13 "smiling"), so the pause is also looked for up to 0.4 s before the join, and taken if clearly quieter."""
    if b0 < a1:
        return quietest(e, b0, a1)
    q, lv = quietest(e, a1 - 0.15, b0 + 0.15, level=True)
    qw, lw = quietest(e, a1 - 0.4, b0 + 0.15, level=True)
    return qw if lw < lv - 6 else q


def stretch(y, f, tmp):
    if abs(f - 1) < 0.005:
        return y
    write_audio(tmp + "_s_in.wav", y)
    run(["rubberband", "-q", "-3", "-t", f"{f:.4f}", tmp + "_s_in.wav", tmp + "_s_out.wav"])
    return read_audio(tmp + "_s_out.wav")


def fade(y, fin, fout):
    y = y.copy()
    a, b = min(int(fin * SR), len(y) // 2), min(int(fout * SR), len(y) // 2)
    if a:
        y[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if b:
        y[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return y


def place_chunks(e, thr, thr_hi, words, spans, vt0, dur):
    """Where each span of a line lies in its take: whisper's words matched to the script, cut at the quietest point
    between chunks, edges found in the sound (refine). Returns (chunks, cuts, [(a, b)], left_out, empty, aligned)."""
    ct = chunk_times(words, spans)
    # whisper's times are not used for a chunk whose words lie mostly on silence (R3.15: "Brightbill. Processing..."
    # put 2.3 s late, in the pause); such a chunk is placed as one not heard
    on = e >= thr
    for c in ct:
        if c["a"] is not None:
            ws = [w for w in words if c["a"] - 0.01 <= w[1] and w[2] <= c["b"] + 0.01 and w[2] > w[1]]
            cover = [float(on[int(w[1] / 0.005):max(int(w[2] / 0.005), int(w[1] / 0.005) + 1)].mean()) for w in ws]
            if cover and np.mean(cover) < 0.35:
                c.update(a=None, b=None, a_end=None, b_start=None, lead=0, trail=0, first_heard=False, on_silence=True)
    # where nothing of a span was heard: place it by the level, in proportion to the spans
    act_t = np.where(e >= thr)[0] * 0.005
    act_t = act_t[act_t > spans[0]["s"] - vt0 - 1.2]
    for ci, c in enumerate(ct):
        if c["a"] is None:
            tot = max(spans[-1]["e"] - spans[0]["s"], 0.1)
            r0, r1 = (act_t[0], act_t[-1]) if len(act_t) else (spans[0]["s"] - vt0, spans[0]["s"] - vt0 + tot)
            c["a"] = r0 + (spans[ci]["s"] - spans[0]["s"]) / tot * (r1 - r0)
            c["b"] = r0 + (spans[ci]["e"] - spans[0]["s"]) / tot * (r1 - r0)
            c["fallback"] = True
    cuts = [0.0]
    for ci in range(1, len(ct)):
        b0, a1 = ct[ci - 1]["b"], ct[ci]["a"]
        cuts.append(join_cut(e, b0, a1))
    cuts.append(dur)
    ab = [refine(e, thr, thr_hi, c["a"], c["b"], cuts[ci], cuts[ci + 1], c.get("first_heard", True),
                 c.get("a_end"), c.get("b_start"), c.get("lead", 0), c.get("trail", 0)) for ci, c in enumerate(ct)]
    # the cuts checked against the sound itself: strong sound that no piece holds, or a piece with no strong
    # sound in it. Whisper's times can be far off in a take of short shouts (P1.08: "fine" put on the "Whoa!"):
    # if the take has as many bursts of speech as the line has spans, the spans take the bursts in order.
    left, empty = check_cuts(e, thr_hi, ab, cuts)
    bursts, aligned = speech_bursts(e, thr_hi), False
    fits = len(bursts) == len(spans) and all(
        0.3 * (sp["e"] - sp["s"]) <= s1 - s0 <= 3.0 * (sp["e"] - sp["s"]) + 0.5 and -1.5 <= s0 - (sp["s"] - vt0) <= 3.0
        for (s0, s1), sp in zip(bursts, spans))
    if (left or empty) and fits:
        cuts = [0.0] + [quietest(e, bursts[i - 1][1], bursts[i][0]) for i in range(1, len(bursts))] + [dur]
        g, ab = int(0.07 / 0.005), []
        for ci, (s0, s1) in enumerate(bursts):
            k0 = run_edge(on, int(s0 / 0.005), -1, int(cuts[ci] / 0.005), g)
            k1 = run_edge(on, int(round((s1 - 0.02) / 0.005)), 1, min(int(cuts[ci + 1] / 0.005), len(e) - 1), g)
            ab.append((k0 * 0.005, k1 * 0.005 + 0.02))
        aligned = True
        left, empty = check_cuts(e, thr_hi, ab, cuts)
    return ct, cuts, ab, left, empty, aligned


def stage_voices():
    data = load_data()
    owner = {r: c["name"] for c in data["cast"] for r in c["roles"]}
    takes = json.load(open(os.path.join(TAKES, "takes.json")))
    pre = data.get("prefix", "")       # takes of robot and panda are named R1.01, P1.01
    tmpd = os.path.join(WORK, "_voices_tmp")
    os.makedirs(tmpd, exist_ok=True)
    # pass 1 (cached): clean every take, hear its words, measure its tone
    clean, info, spectra = {}, {}, {}
    for sc in data["scenes"]:
        for l in sc["lines"]:
            lid = l["id"]
            cpath, jpath = os.path.join(tmpd, f"{lid}_clean.wav"), os.path.join(tmpd, f"{lid}.json")
            if os.path.exists(cpath) and os.path.exists(jpath):
                y, inf = read_audio(cpath), json.load(open(jpath))
            else:
                y, inf = clean_take(read_audio(os.path.join(TAKES, f"{pre}{lid}.wav")), os.path.join(tmpd, lid))
                inf["words"] = whisper_words(y, l["text"], os.path.join(tmpd, lid))
                write_audio(cpath, y)
                json.dump(inf, open(jpath, "w"))
            clean[lid], info[lid] = y, inf
            spectra.setdefault(owner[l["role"]], []).append(ltas(y))
    missing = [sc["key"] for sc in data["scenes"] if not os.path.exists(os.path.join(WORK, f"{sc['key']}_dialogue.wav"))]
    if missing:
        print("takes cleaned and transcribed; run the separate stage first for", missing)
        return
    eqs = eq_curves(spectra)
    report = {"eq": {p: [round(float(v), 1) for v in g] for p, g in eqs.items()}, "lines": {}, "pieces": []}
    for sc in data["scenes"]:
        name, length = sc["key"], sc["length"]
        dial = read_audio(os.path.join(WORK, f"{name}_dialogue.wav"), ch=2).mean(axis=0)
        orig_db = {}
        for l in sc["lines"]:
            parts = [dial[int(max(0, sp["s"] - 0.05) * SR):int((sp["e"] + 0.05) * SR)] for sp in l["spans"]]
            orig_db[l["id"]] = active_rms_db(np.concatenate(parts))
        med = float(np.median(list(orig_db.values())))
        track = np.zeros(int((length + 3) * SR), np.float32)
        plan = []
        for l in sc["lines"]:
            lid, who, t = l["id"], owner[l["role"]], takes[pre + l["id"]]
            target = med + float(np.clip(orig_db[lid] - med, -LEVEL_SPREAD, LEVEL_SPREAD)) + VOICE_LIFT_DB
            y = apply_eq(clean[lid], eqs[who])
            y *= 10 ** ((target - active_rms_db(y)) / 20)
            e = env_db(y)
            heard_db = e[e > -100]
            thr = max(np.percentile(e, 97) - 28, (np.percentile(heard_db, 8) + 10) if len(heard_db) else -100)
            thr_hi = max(np.percentile(e, 97) - 20, thr + 4)
            dur, spans = len(y) / SR, l["spans"]
            words = heard_words(info[lid]["words"])
            ct, cuts, ab, left, empty, aligned = place_chunks(e, thr, thr_hi, words, spans, t["vt0"], dur)
            # two pieces of a line holding the same sound would say it twice
            shared = [ci for ci in range(1, len(ab)) if ab[ci][0] < ab[ci - 1][1] - 0.1]
            report["lines"][lid] = {"left_out": left, "empty": empty, "aligned": aligned, "shared": shared}
            if left or empty or aligned or shared:
                print(f"  {lid} ({who}):" + (" spans set on the take's bursts of speech;" if aligned else "")
                      + (f" sound left out of the pieces at {left} (take s, s);" if left else "")
                      + (f" pieces with no speech: {empty}" if empty else "")
                      + (f" pieces holding the sound of the one before: {shared}" if shared else ""))
            for ci, (c, sp) in enumerate(zip(ct, spans)):
                a, b = ab[ci]
                ws = [w for w in words if c["a"] - 0.01 <= w[1] and w[2] <= c["b"] + 0.01]
                lost = 0 if aligned else sum(      # a word wholly outside every piece of the line, with speech in it
                    1 for w in ws if all(w[2] < a_ + 0.02 or w[1] > b_ - 0.02 for a_, b_ in ab)
                    and (e[int(w[1] / 0.005):int(w[2] / 0.005) + 1] >= thr_hi).any())
                a0, b0 = max(cuts[ci], a - PRE_M), min(cuts[ci + 1], b + POST_M)
                speech, want = max(b - a, 0.05), sp["e"] - sp["s"]
                piece, removed = y[int(a0 * SR):int(b0 * SR)], 0.0
                if speech > want * 1.08:      # longer than the actor: first take out some of our own long pauses
                    piece, removed = squeeze_pauses(piece, a - a0, speech, thr, speech - want)
                    speech -= removed
                f = want / speech
                f = 1.0 if sp["vo"] or abs(f - 1) <= 0.04 else float(np.clip(f, *STRETCH))
                plan.append({"line": lid, "ci": ci, "who": who, "vo": bool(sp["vo"]), "y": piece,
                             "pre": a - a0, "speech": speech, "f": f, "start": sp["s"], "want": round(want, 3),
                             "raw_err": round(t["vt0"] + a - sp["s"], 3), "heard": c["heard"], "words": c["words"],
                             "fallback": bool(c.get("fallback")), "level_db": round(target, 1), "pause_cut": round(removed, 3), "lost_words": lost,
                             "orig_db": round(orig_db[lid], 1), "take_a": round(a, 3), "take_b": round(b, 3),
                             "aligned": aligned})
        # a piece must not run into the next one: shorten it (to SQUEEZE_MIN), then start the next one up to
        # MAX_SHIFT later; whatever is left overlaps
        plan.sort(key=lambda p: p["start"])
        for p, q in zip(plan, plan[1:]):
            limit = q["start"] - 0.06
            if p["start"] + p["speech"] * p["f"] > limit:
                need = (limit - p["start"]) / p["speech"]
                if need < p["f"]:
                    p["f"] = max(need, SQUEEZE_MIN)
                over = p["start"] + p["speech"] * p["f"] - limit
                if over > 0:
                    q["shift"] = round(min(over, MAX_SHIFT_VO if q["vo"] else MAX_SHIFT), 3)
                    q["start"] += q["shift"]
                    p["overlap"] = round(max(0.0, over - q["shift"]), 3)
        for k, p in enumerate(plan):
            z = stretch(p["y"], p["f"], os.path.join(tmpd, f"{p['line']}_{p['ci']}"))
            s0 = p["start"] - p["pre"] * p["f"]
            on, off = p["start"], p["start"] + p["speech"] * p["f"]
            if k + 1 < len(plan):
                q = plan[k + 1]
                stop = max(q["start"] - q["pre"] * q["f"], off + 0.04)
                z = z[:max(int((stop - s0) * SR), 1)]
            tail = len(z) / SR - (off - s0)
            z = fade(z, min(0.015, max(0.005, p["pre"] * p["f"])), float(np.clip(tail, 0.01, 0.05)))
            i0 = int(round(s0 * SR))
            if i0 < 0:
                z, i0 = z[-i0:], 0
            track[i0:i0 + len(z)] += z[:len(track) - i0]
            report["pieces"].append({k2: (round(v, 3) if isinstance(v, float) else v) for k2, v in p.items() if k2 != "y"}
                                    | {"scene": name, "on": round(on, 3), "off": round(off, 3)})
        write_audio(os.path.join(WORK, f"{name}_voice.wav"), track[:int(round(length * SR))])
        print(f"{name}: {len(plan)} pieces, level {med:+.1f} dB (scene's original dialogue)")
    json.dump(report, open(os.path.join(WORK, "voices.json"), "w"), indent=1)
    P = report["pieces"]
    errs = np.array([abs(p["raw_err"]) for p in P])
    st = [p["f"] for p in P if p["f"] != 1.0]
    print(f"{len(P)} pieces: recorded start was off by >0.1 s in {int((errs > 0.1).sum())} (median {np.median(errs):.2f} s),"
          f" now on the actor's start; stretched {len(st)} ({min(st, default=1):.2f}-{max(st, default=1):.2f});"
          f" words outside the cut (check!): {sum(p['lost_words'] for p in P)};"
          f" lines with sound left out, a piece without speech or two pieces of one sound (check!):"
          f" {sum(1 for v in report['lines'].values() if v['left_out'] or v['empty'] or v.get('shared'))};"
          f" lines set on their bursts of speech: {sum(1 for v in report['lines'].values() if v['aligned'])};"
          f" pauses shortened in {sum(1 for p in P if p['pause_cut'])} ({sum(p['pause_cut'] for p in P):.1f} s);"
          f" started later to avoid overlap: {sum(1 for p in P if p.get('shift'))}; words not heard: "
          f"{sum(p['fallback'] for p in P)}; still overlapping: {sum(1 for p in P if p.get('overlap'))}")
    print("tone correction per person (dB at", BANDS, "):", report["eq"])


# ---------------------------------------------------------------- mix
DUCK_DB = 3.0            # music and effects go down this much under a voice,
SMR_DB = 12.0            # and further, up to DUCK_MAX_DB in all, where they would come within SMR_DB of our voice in
DUCK_MAX_DB = 9.0        # the speech band (300-4000 Hz): loud music under a line masked words (R1 of the robot, S3 of Gump)
DIALOGUE_DB = -27.0      # each scene is turned up or down as a whole so our voices sit here: the four clips come from
                         # different uploads (S1 was 10 dB quieter than S2), so the film would jump in level otherwise


def band_db(x, lo=300, hi=4000, hop=0.01, win=0.04, block=4000):
    """Level (dB) of the <lo>-<hi> Hz band in <win> s windows every <hop> s."""
    n, h = int(SR * win), int(SR * hop)
    if len(x) < n:
        return np.full(1, -120.0)
    f = np.fft.rfftfreq(n, 1 / SR)
    band, w = (f >= lo) & (f <= hi), np.hanning(n)
    st = np.arange(0, len(x) - n + 1, h)
    out = np.empty(len(st))
    for i in range(0, len(st), block):
        fr = np.stack([x[k:k + n] for k in st[i:i + block]]) * w
        out[i:i + block] = 10 * np.log10((np.abs(np.fft.rfft(fr, axis=1))[:, band] ** 2).sum(axis=1) + 1e-12)
    return out


def follow(target, attack, release, rate):
    """One-pole smoothing of a gain curve (dB): quick to go down, slow to come back."""
    out = np.empty_like(target)
    aa, ar = math.exp(-1 / (attack * rate)), math.exp(-1 / (release * rate))
    g = 0.0
    for i in range(len(target)):
        a = aa if target[i] < g else ar
        g = a * g + (1 - a) * target[i]
        out[i] = g
    return out


def notch(x, a, b, hz, n_fft=4096, hop=256):
    """x (stereo) with a pure tone taken out between a and b s: the bins within 25 Hz of it cleared (open again by
    50 Hz) in the frames there. Outside a-0.06 .. b+0.06 the frames are untouched, so x is unchanged there."""
    i0, i1 = max(int((a - 0.25) * SR), 0), min(int((b + 0.25) * SR), x.shape[1])
    win = np.hanning(n_fft + 1)[:-1]
    keep = np.clip((np.abs(np.fft.rfftfreq(n_fft, 1 / SR) - hz) - 25) / 25, 0, 1)
    y = x.copy()
    for c, ch in enumerate(x[:, i0:i1]):
        pad = np.pad(ch, (n_fft // 2, n_fft // 2 + hop))
        nfr = (len(pad) - n_fft) // hop + 1
        X = np.fft.rfft(np.lib.stride_tricks.sliding_window_view(pad, n_fft)[::hop][:nfr] * win, axis=1)
        t = (i0 + np.arange(nfr) * hop) / SR                                # frame centres
        on = ((t > a - 0.06) & (t < b + 0.06))[:, None]
        X = np.where(on, X * keep[None, :], X)
        out, wsum = np.zeros(len(pad)), np.zeros(len(pad))
        for i, f in enumerate(np.fft.irfft(X, n=n_fft, axis=1)):
            out[i * hop:i * hop + n_fft] += f * win
            wsum[i * hop:i * hop + n_fft] += win ** 2
        y[c, i0:i1] = (out / np.maximum(wsum, 1e-8))[n_fft // 2:n_fft // 2 + i1 - i0]
    return y


def read_me(name):
    """A scene's music and effects (stereo), its censor bleeps taken out (PROJECTS "bleeps")."""
    x = read_audio(os.path.join(WORK, f"{name}_me.wav"), ch=2)
    for key, a, b, hz in PROJ.get("bleeps", []):
        if key == name:
            x = notch(x, a, b, hz)
    return x


def stage_mix():
    data = load_data()
    gains = {}
    for sc in data["scenes"]:
        name, n = sc["key"], int(round(sc["length"] * SR))
        music = fit(read_me(name), n)
        voice = fit(read_audio(os.path.join(WORK, f"{name}_voice.wav")), n)
        dial = fit(read_audio(os.path.join(WORK, f"{name}_dialogue.wav"), ch=2).mean(axis=0), n)
        hop = 0.005
        ev, ed = env_db(voice, hop=hop, win=0.03), env_db(dial, hop=hop, win=0.03)
        vref, dref = active_rms_db(voice), active_rms_db(dial)
        # duck under our voices, and a little where the original dialogue was (hides what is left of it); while we
        # speak, deeper where the music would mask the words
        kv = np.clip((ev - (vref - 22)) / 10, 0, 1)
        key = np.maximum(kv, 0.6 * np.clip((ed - (dref - 22)) / 10, 0, 1))
        smr = band_db(voice) - band_db(music.mean(axis=0))
        smr = np.interp(np.arange(len(ev)) * hop + 0.015, np.arange(len(smr)) * 0.01 + 0.02, smr)   # window centres
        need = np.clip(SMR_DB - smr, 0, DUCK_MAX_DB) * kv
        gdb = follow(-np.maximum(DUCK_DB * key, need), 0.04, 0.45, 1 / hop)
        g = 10 ** (np.interp(np.arange(n) / SR, np.arange(len(gdb)) * hop + 0.015, gdb) / 20)
        # the scene's fades (already in its music and effects, cut with the scene) are not put on our voices: a
        # voice in them keeps its level (P1 of the panda starts with "Po!" at 0.1 s), only the very edges are smoothed
        a, b = int(sc["fin"] * SR), int(sc["fout"] * SR)
        fv = np.ones(n, np.float32)
        fv[:int(0.02 * SR)], fv[n - int(0.15 * SR):] = np.linspace(0, 1, int(0.02 * SR)), np.linspace(1, 0, int(0.15 * SR))
        edge = max(float(np.abs(voice[:a]).max(initial=0)), float(np.abs(voice[n - b:]).max(initial=0)))
        gains[name] = round(DIALOGUE_DB - vref, 2)
        mix = (music * g[None, :] + (voice * fv)[None, :]) * 10 ** (gains[name] / 20)
        write_audio(os.path.join(WORK, f"{name}_mix.wav"), mix)
        print(f"{name}: voices {vref:.1f} dB (original dialogue {dref:.1f} dB), scene turned {gains[name]:+.1f} dB,"
              f" music ducked {-gdb.min():.1f} dB at most (more than {DUCK_DB:.0f} dB for {np.mean(gdb < -DUCK_DB - 0.5) * 100:.0f} %"
              f" of the scene), voice in the scene's fades (kept) {20 * np.log10(edge + 1e-9):.0f} dBFS peak")
    json.dump(gains, open(os.path.join(WORK, "mix_gains.json"), "w"))


# ---------------------------------------------------------------- film
XO = 0.5                 # scenes overlap this much where one fades out and the next fades in
TITLE_IN, TITLE_OUT = (1.2, 1.2), (7.6, 1.4)     # title over the first shot: fade in (start, length), fade out
TITLE_CARD = 5.0                                 # or a title card of its own, this long, before the first scene
CARD_A, CARD_B, CARD_X = 6.5, 7.5, 0.8           # credit cards and their cross-fade
F_SUB = build.av(46, 5)


def harmonic(x, n_fft=4096, hop=1024, k=17):
    """Harmonic part of a stereo signal (median-filter HPSS, soft mask): keeps held notes, drops footsteps and knocks."""
    win = np.hanning(n_fft + 1)[:-1]
    out = []
    for ch in x:
        pad = np.pad(ch, (n_fft // 2, n_fft // 2 + hop))
        nfr = (len(pad) - n_fft) // hop + 1
        fr = np.lib.stride_tricks.sliding_window_view(pad, n_fft)[::hop][:nfr] * win
        X = np.fft.rfft(fr, axis=1)                         # [frames, bins]
        S = np.abs(X)
        h = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(S, ((k // 2, k // 2), (0, 0)), mode="edge"), k, axis=0), axis=-1)
        p = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(S, ((0, 0), (k // 2, k // 2)), mode="edge"), k, axis=1), axis=-1)
        Y = X * (h ** 2 / (h ** 2 + p ** 2 + 1e-12))
        y = np.zeros(len(pad))
        wsum = np.zeros(len(pad))
        for i, f in enumerate(np.fft.irfft(Y, n=n_fft, axis=1)):
            y[i * hop:i * hop + n_fft] += f * win
            wsum[i * hop:i * hop + n_fft] += win ** 2
        out.append((y / np.maximum(wsum, 1e-8))[n_fft // 2:n_fft // 2 + len(ch)])
    return np.array(out, dtype=np.float32)


PAD_CHORDS = [(45, (57, 60, 64, 71), 76),     # Am(add9): A2 | A3 C4 E4 B4 | bell E5
              (41, (57, 60, 64, 67), 72),     # Fmaj9:    F2 | A3 C4 E4 G4 | bell C5
              (48, (55, 60, 64, 74), 79),     # Cadd9:    C3 | G3 C4 E4 D5 | bell G5
              (43, (55, 59, 62, 64), 74)]     # G6:       G2 | G3 B3 D4 E4 | bell D5
_PAD = []


def pad_take(seconds=64.0, step=4.0):
    """The pad (MIDI notes above), <seconds> long at -20 dB: a chord every <step> s that swells in over 1.8 s and
    fades over 2.5 s into the next; each note two voices 4 cents apart (six soft harmonics), the bass three; a soft
    bell on each chord; a slow swell of the whole; low-passed at 4 kHz; in a 2.4 s synthetic room. Always made the
    same and this long, so any bed cut from it starts sample for sample like a shorter one (program.py makes the
    credits music longer). Made once per run."""
    if _PAD:
        return _PAD[0]
    n = int(seconds * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(2026)
    hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
    x = np.zeros((2, n))
    for k in range(int(seconds / step) + 1):
        bass, notes, bell = PAD_CHORDS[k % len(PAD_CHORDS)]
        a = k * step - 0.6
        i0, i1 = max(int(a * SR), 0), min(int((a + step + 3.1) * SR), n)
        if i0 >= n:
            break
        tt = t[i0:i1] - a
        env = np.sin(np.clip(tt / 1.8, 0, 1) * np.pi / 2) ** 2 * np.cos(np.clip((tt - step - 0.6) / 2.5, 0, 1) * np.pi / 2) ** 2
        for m, amp, nh in [(bass, 0.22, 3)] + [(m, 0.16, 6) for m in notes]:
            for side, cents in ((0, -4.0), (1, 4.0)):
                f = hz(m) * 2 ** (cents / 1200)
                v = sum(np.sin(2 * np.pi * h * f * tt + rng.uniform(0, 2 * np.pi)) / h ** 1.6 for h in range(1, nh + 1))
                x[side, i0:i1] += amp * env * v
                x[1 - side, i0:i1] += 0.35 * amp * env * v
        j0, j1 = int((k * step + 0.25) * SR), min(int((k * step + 4.25) * SR), n)
        if j0 < n:
            tb = t[j0:j1] - (k * step + 0.25)
            fb = hz(bell)
            v = (np.sin(2 * np.pi * fb * tb) + 0.25 * np.sin(2 * np.pi * 2.76 * fb * tb) * np.exp(-tb / 0.4)) * \
                np.exp(-tb / 1.3) * np.clip(tb / 0.004, 0, 1)
            x[k % 2, j0:j1] += 0.09 * v
            x[1 - k % 2, j0:j1] += 0.05 * v
    x *= 1 + 0.12 * np.sin(2 * np.pi * t / 9.0)
    f = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(np.fft.rfft(x, axis=1) / (1 + (f / 4000.0) ** 4), n=n, axis=1)
    # the room: decaying noise (different on each side), its tail darker
    ln = int(2.8 * SR)
    ti = np.arange(ln) / SR
    m = 1 << int(np.ceil(np.log2(n + ln)))
    fm = np.fft.rfftfreq(m, 1 / SR)
    wet = []
    for side in range(2):
        ir = rng.standard_normal(ln) * np.exp(-6.9 * ti / 2.4) * (ti > 0.025)
        IR = np.fft.rfft(ir, m) / (1 + (fm / 5000.0) ** 2)
        wet.append(np.fft.irfft(np.fft.rfft(x[side], m) * IR, m)[:n])
    wet = np.array(wet)
    x = x + 0.45 * wet * np.sqrt(np.mean(x ** 2) / np.mean(wet ** 2))
    x *= 10 ** (-20 / 20) / np.sqrt(np.mean(x[:, int(2 * SR):] ** 2))
    _PAD.append(x.astype(np.float32))
    return _PAD[0]


def music_bed(bed, length, fin=1.5, fout=3.5):
    """<length> s of a scene's music and effects (bed = (scene, from s, dB, held tones only?)), faded in and out;
    scene "pad": the pad, at <dB> from its -20 dB."""
    name, t0, gain_db, held = bed
    if name == "pad":
        me = pad_take()
        assert t0 + length <= me.shape[1] / SR, "the pad is too short for this bed"
    else:
        me = read_me(name)
        gain_db += json.load(open(os.path.join(WORK, "mix_gains.json")))[name]       # same turn as its scene
    x = me[:, int(t0 * SR):int((t0 + length) * SR)]
    x = (harmonic(x) if held else x) * 10 ** (gain_db / 20)
    env = np.ones(x.shape[1], np.float32)
    a, b = int(fin * SR), int(fout * SR)
    env[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    env[-b:] = np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x * env


def timeline(data):
    starts, t = [], (TITLE_CARD - XO if PROJ["title"] == "card" else 0.0)
    for k, sc in enumerate(data["scenes"]):
        t -= XO if k else 0.0
        starts.append(t)
        t += sc["length"]
    cred = t - XO
    return starts, cred, cred + CARD_A + CARD_B - CARD_X


def card_bg():
    base, warm = build.TEXT.get("bg", ((28, 15, 9), (78, 46, 29)))
    bg = Image.new("RGB", (FW, FH), base)
    glow = Image.new("L", (FW, FH), 0)
    ImageDraw.Draw(glow).ellipse([FW * 0.12, FH * 0.05, FW * 0.88, FH * 1.0], fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(240))
    return Image.composite(Image.new("RGB", (FW, FH), warm), bg, glow).convert("RGBA")


def shadowed(img, draw_fn, blur=6, alpha=200):
    """Draw text twice: blurred black underneath, then the text itself."""
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sh), (0, 0, 0, alpha))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(blur)))
    draw_fn(ImageDraw.Draw(img), None)
    return img


def title_png(path):
    """The title: over the first shot (transparent, with a soft dark halo) or a card of its own."""
    card = PROJ["title"] == "card"
    dy = 200 if card else 0             # a card has the whole frame: the block sits in the middle
    if card:
        img = card_bg()
    else:
        img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        halo = Image.new("L", (FW, FH), 0)
        ImageDraw.Draw(halo).ellipse([FW / 2 - 560, 170, FW / 2 + 560, 540], fill=110)
        shade = Image.new("RGBA", (FW, FH), (10, 6, 3, 255))
        shade.putalpha(halo.filter(ImageFilter.GaussianBlur(80)))
        img = Image.alpha_composite(img, shade)
    fe = build.icon(250, -14)
    ix, iy = int(FW / 2 - fe.width / 2), 178 + dy + (build.feather(250, -14).height - fe.height) // 2   # centred as the feather
    if build.TEXT.get("icon"):          # a rounder icon than the feather keeps clear of the title's letters
        iy = min(iy, 300 + dy - 12 - fe.height)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.alpha_composite(Image.merge("RGBA", (*[Image.new("L", fe.size, 0)] * 3, fe.getchannel("A"))), (ix, iy))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(5)))
    img.alpha_composite(fe, (ix, iy))

    def text(d, col):
        d.text((FW / 2, 300 + dy), build.TEXT["title"], font=build.at(132, 3), fill=col or (250, 242, 230), anchor="ma")
        build.spaced(d, (FW / 2, 462 + dy), "AIFU EDITION", build.av(36, 2), col or (244, 208, 140), 11, anchor_center=True)
    img = shadowed(img, text, blur=7, alpha=230 if not card else 150)
    (img.convert("RGB") if card else img).save(path)


def credit_rows(data):
    rows, cast = [], data["cast"]
    if PROJ.get("order"):
        cast = sorted(cast, key=lambda c: PROJ["order"].index(c["roles"][0]))
    for c in cast:
        labels = []
        for r in c["roles"]:
            full = data["roles"][r]
            base = re.sub(r"\s*\d+$", "", full)
            lab = {"Boy": "Boys", "Bully": "Bullies"}.get(base, base) if base != full else full
            if lab not in labels:
                labels.append(lab)
        rows.append((" · ".join(labels).upper(), c["name"]))
    return rows


def card_a_png(data, path):
    """Voice cast: roles right-aligned left of the middle (two lines if long), names to the right."""
    img = card_bg()
    fe = build.icon(200, -12)
    img.alpha_composite(fe, (int(FW / 2 - fe.width / 2), 190 + (build.feather(200, -12).height - fe.height) // 2))
    d = ImageDraw.Draw(img)
    build.spaced(d, (FW / 2, 358), "VOICE CAST", build.av(30, 2), (240, 205, 136), 9, anchor_center=True)
    f_role, f_name = build.av(30, 2), build.at(58, 3)
    width = lambda t: sum(f_role.getlength(c) for c in t) + 3 * (len(t) - 1)
    rows = []
    for role, name in credit_rows(data):
        parts = role.split(" · ")
        lines = [role]
        if width(role) > 820:           # two lines, split where the longer one is shortest
            k = min(range(1, len(parts)), key=lambda k: max(width(" · ".join(parts[:k])), width(" · ".join(parts[k:]))))
            lines = [" · ".join(parts[:k]), " · ".join(parts[k:])]
        rows.append((lines, name))
    gap = 108 if len(rows) <= 4 else 100
    heights = [gap + 40 * (len(ls) - 1) for ls, _ in rows]
    y = 460 + max(0, (4 * 108 - sum(heights)) // 2)
    for (lines, name), h in zip(rows, heights):
        top = y + 20 - 20 * (len(lines) - 1)
        for k, ln in enumerate(lines):
            build.spaced(d, (FW / 2 - 40 - width(ln), top + 40 * k), ln, f_role, (196, 178, 162), 3)
        d.text((FW / 2 + 40, y), name, font=f_name, fill=(250, 242, 230))
        y += h
    img.convert("RGB").save(path)


def card_b_png(path):
    img = card_bg()
    d = ImageDraw.Draw(img)
    d.text((FW / 2, 200), build.TEXT["title"] + ": AIFU Edition", font=build.at(72, 3), fill=(250, 242, 230), anchor="ma")
    gi = build.ImageFont.truetype(build.GI, 42)
    d.text((FW / 2, 330), "An original English parody script,", font=gi, fill=(232, 192, 128), anchor="ma")
    d.text((FW / 2, 386), "written and voiced by our group.", font=gi, fill=(232, 192, 128), anchor="ma")
    f = build.av(32, 5)
    d.text((FW / 2, 520), PROJ["footage"], font=f, fill=(206, 192, 180), anchor="ma")
    d.text((FW / 2, 566), "Used for an educational project only.", font=f, fill=(206, 192, 180), anchor="ma")
    build.spaced(d, (FW / 2, 690), "AIFU  ·  ENGLISH PHILOLOGY  ·  SPEAKING  ·  2026", build.av(28, 2), (240, 205, 136), 6,
                 anchor_center=True)
    d.text((FW / 2, 800), "Thank you for watching!", font=build.at(56, 3), fill=(250, 242, 230), anchor="ma")
    img.convert("RGB").save(path)


def sub_png(text, path):
    """One subtitle: centred in the black bar, or over the picture (bottom line always at the same height, narrower so
    it keeps clear of the channel's mark in the corner, a thin black outline and a soft dark halo)."""
    img = Image.new("RGBA", (FW, SUB_H), (0, 0, 0, 0))
    lines = build.wrap(text, F_SUB, 1700 if BAR else 1320)      # the mark: x 1640-1800, y 980-1005
    lh = 54
    top = (BAR - lh * len(lines)) / 2 - 2 if BAR else SUB_H - 24 - lh * len(lines)

    def draw(d, col):
        for i, ln in enumerate(lines):
            if BAR:
                d.text((FW / 2, top + i * lh + (2 if col else 0)), ln, font=F_SUB, fill=col or (255, 255, 255, 255), anchor="ma")
            else:
                d.text((FW / 2, top + i * lh + (2 if col else 0)), ln, font=F_SUB, fill=col or (255, 255, 255, 255),
                       anchor="ma", stroke_width=6 if col else 2, stroke_fill=col or (0, 0, 0, 255))
    shadowed(img, draw, blur=2.5 if BAR else 3.5, alpha=255 if BAR else 190).save(path)
    return lines


def subtitle_events(data, starts):
    rep = json.load(open(os.path.join(WORK, "voices.json")))
    text = {(l["id"], ci): sp["t"] for sc in data["scenes"] for l in sc["lines"] for ci, sp in enumerate(l["spans"])}
    scene_of = {sc["key"]: k for k, sc in enumerate(data["scenes"])}
    ev = []
    for p in sorted(rep["pieces"], key=lambda p: starts[scene_of[p["scene"]]] + p["on"]):
        k = scene_of[p["scene"]]
        on, end, t = p["on"] + starts[k], p["off"] + starts[k], text[(p["line"], p["ci"])].strip()
        if ev and ev[-1]["line"] == p["line"] and on - ev[-1]["end"] < 0.8 and len(ev[-1]["t"]) + len(t) < 88:
            ev[-1]["end"], ev[-1]["t"] = end, ev[-1]["t"] + " " + t
        else:
            # a subtitle leaves by the middle of its scene's fade into the next one (P3.30 "Byeee!" of the panda)
            ev.append({"line": p["line"], "on": on, "end": end, "t": t,
                       "limit": starts[k] + data["scenes"][k]["length"] - XO / 2})
    for e in ev:
        e["show"] = e["on"] - 0.10
        e["hide"] = min(max(e["end"] + 0.45, e["show"] + 1.0), max(e.pop("limit"), e["end"] + 0.1))
    for a, b in zip(ev, ev[1:]):
        if a["hide"] > b["show"] - 0.08:
            a["hide"] = max(b["show"] - 0.08, a["show"] + 0.5)
            b["show"] = max(b["show"], a["hide"] + 0.04)
    return ev


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def stage_film():
    data = load_data()
    starts, cred, total = timeline(data)
    fd = os.path.join(WORK, "film")
    os.makedirs(fd, exist_ok=True)
    # sound: the scene mixes on the film's timeline, brought to -16 LUFS, peaks held under -1.5 dBTP; made anew
    # every time (it takes seconds, and a kept copy would hide a new mix or bed)
    audio = os.path.join(fd, "film_audio.wav")
    n = int(round(total * SR))
    film = np.zeros((2, n + SR), np.float32)
    for k, sc in enumerate(data["scenes"]):
        m = read_audio(os.path.join(WORK, f"{sc['key']}_mix.wav"), ch=2)
        i0 = int(round(starts[k] * SR))
        film[:, i0:i0 + m.shape[1]] += m
    beds = []
    if PROJ["title"] == "card" and PROJ["open_bed"]:     # under the title card, out as the first scene comes in
        beds.append((0.0, music_bed(PROJ["open_bed"], starts[0] + data["scenes"][0]["fin"] + 0.3, fin=0.8, fout=1.6)))
    if PROJ["bed"]:
        beds.append((cred, music_bed(PROJ["bed"], total - cred)))
    for t0, bed in beds:
        i0 = int(round(t0 * SR))
        film[:, i0:i0 + bed.shape[1]] += bed[:, :film.shape[1] - i0]
    write_audio(os.path.join(fd, "film_raw.wav"), film[:, :n])
    js = run(["ffmpeg", "-hide_banner", "-i", os.path.join(fd, "film_raw.wav"), "-af",
              "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    meas = json.loads(js[js.rindex("{"):js.rindex("}") + 1])
    gain = -16.0 - float(meas["input_i"])
    run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(fd, "film_raw.wav"), "-af",
         f"volume={gain:.2f}dB,alimiter=limit=0.79:attack=3:release=60:level=false", "-c:a", "pcm_f32le", audio])
    js = run(["ffmpeg", "-hide_banner", "-i", audio, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
              "-f", "null", "-"])
    out = json.loads(js[js.rindex("{"):js.rindex("}") + 1])
    print(f"sound: {meas['input_i']} -> {out['input_i']} LUFS, true peak {out['input_tp']} dBTP, LRA {out['input_lra']}")
    # pictures for the title, the credits and the subtitles
    title, ca, cb = (os.path.join(fd, f) for f in ("title.png", "card_a.png", "card_b.png"))
    title_png(title)
    card_a_png(data, ca)
    card_b_png(cb)
    ev = subtitle_events(data, starts)
    sd = os.path.join(fd, "subs")
    os.makedirs(sd, exist_ok=True)
    blank = os.path.join(sd, "blank.png")
    Image.new("RGBA", (FW, SUB_H), (0, 0, 0, 0)).save(blank)
    lst, srt, t = ["ffconcat version 1.0"], [], 0.0
    for i, e in enumerate(ev):
        if e["show"] > t + 0.001:
            lst += [f"file '{blank}'", f"duration {e['show'] - t:.3f}"]
        p = os.path.join(sd, f"sub_{i:03d}.png")
        lines = sub_png(e["t"], p)
        lst += [f"file '{p}'", f"duration {e['hide'] - e['show']:.3f}"]
        srt += [str(i + 1), f"{srt_time(e['show'])} --> {srt_time(e['hide'])}", *lines, ""]
        t = e["hide"]
    lst += [f"file '{blank}'", f"duration {max(total - t, 0.1):.3f}", f"file '{blank}'"]
    open(os.path.join(sd, "subs.ffconcat"), "w").write("\n".join(lst) + "\n")
    open(os.path.join(OUT, NAME + ".srt"), "w", encoding="utf-8").write("\n".join(srt))
    json.dump(ev, open(os.path.join(fd, "subs.json"), "w"), indent=1)
    print(f"{len(ev)} subtitles; film {total:.2f}s; scenes start at {[round(s, 2) for s in starts]}, credits {cred:.2f}")

    n = len(data["scenes"])           # inputs: scenes 0..n-1, title n, cast card n+1, last card n+2, sound n+3, subs n+4
    card = PROJ["title"] == "card"

    def graph(with_subs):
        g = []
        for k in range(n):
            g.append(f"[{k}:v]setpts=PTS-STARTPTS,fps={FPS},pad={FW}:{FH}:0:{BAR}:black,setsar=1,format=yuv420p,"
                     f"settb=1001/24000[s{k}]")
        g.append(f"[{n + 1}:v]fps={FPS},format=yuv420p,setsar=1,fade=t=in:st=0:d=0.8,settb=1001/24000[ca]")
        g.append(f"[{n + 2}:v]fps={FPS},format=yuv420p,setsar=1,fade=t=out:st={CARD_B - 1.2}:d=1.2,settb=1001/24000[cb]")
        g.append(f"[ca][cb]xfade=transition=fade:duration={CARD_X}:offset={CARD_A - CARD_X:.3f}[cr]")
        if card:     # the title card fades in from black and dissolves into the first scene
            g.append(f"[{n}:v]fps={FPS},format=yuv420p,setsar=1,fade=t=in:st=0:d=1.0,settb=1001/24000[tc]")
            g.append(f"[tc][s0]xfade=transition=fade:duration={XO}:offset={starts[0]:.3f}[j0]")
            cur = "j0"
        else:
            cur = "s0"
        for k in range(1, n):
            g.append(f"[{cur}][s{k}]xfade=transition=fade:duration={XO}:offset={starts[k]:.3f}[j{k}]")
            cur = f"j{k}"
        g.append(f"[{cur}][cr]xfade=transition=fade:duration={XO}:offset={cred:.3f}[jc]")
        if card:
            g.append("[jc]null[vt]")
        else:
            g.append(f"[{n}:v]fps={FPS},format=rgba,fade=t=in:st={TITLE_IN[0]}:d={TITLE_IN[1]}:alpha=1,"
                     f"fade=t=out:st={TITLE_OUT[0]}:d={TITLE_OUT[1]}:alpha=1[tt]")
            g.append("[jc][tt]overlay=0:0:eof_action=pass:format=auto[vt]")
        if with_subs:
            g.append(f"[{n + 4}:v]format=rgba[sb]")
            g.append(f"[vt][sb]overlay=0:{SUB_Y}:eof_action=pass:format=auto,format=yuv420p[vout]")
        else:
            g.append("[vt]format=yuv420p[vout]")
        return ";".join(g)

    ins = []
    for sc in data["scenes"]:
        ins += ["-i", os.path.join(WORK, f"{sc['key']}_pic.mkv")]
    ins += ["-loop", "1", "-framerate", FPS, "-t", f"{TITLE_CARD if card else TITLE_OUT[0] + TITLE_OUT[1] + 0.5}", "-i", title,
            "-loop", "1", "-framerate", FPS, "-t", f"{CARD_A}", "-i", ca,
            "-loop", "1", "-framerate", FPS, "-t", f"{CARD_B}", "-i", cb,
            "-i", audio,
            "-f", "concat", "-safe", "0", "-i", os.path.join(sd, "subs.ffconcat")]
    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-tune", PROJ["tune"], "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-r", FPS, "-g", "48", "-c:a", "aac", "-b:a", "256k", "-ar", str(SR),
           "-movflags", "+faststart", "-t", f"{total:.3f}", "-metadata", f"title={build.TEXT['title']}: AIFU Edition"]
    for with_subs, suffix in ((False, ""), (True, "-subtitles")):
        out = os.path.join(OUT, NAME + suffix + ".mp4")
        run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", graph(with_subs), "-map", "[vout]",
             "-map", f"{n + 3}:a", *enc, out + ".part.mp4"])
        os.replace(out + ".part.mp4", out)
        print(out, f"{os.path.getsize(out) / 2**20:.1f} MiB")
    # phone copy (fits a 30 MiB message): 960x540, subtitles in, two-pass
    src, out = os.path.join(OUT, NAME + "-subtitles.mp4"), os.path.join(OUT, NAME + "-telefon.mp4")
    kbps = int((29.0 * 2**20 * 8 / total - 96000) / 1000 * 0.97)
    log = os.path.join(fd, "x264pass")
    common = ["-vf", "scale=960:540:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-tune", PROJ["tune"], "-b:v", f"{kbps}k",
              "-pix_fmt", "yuv420p", "-passlogfile", log]
    run(["ffmpeg", "-v", "error", "-y", "-i", src, *common, "-pass", "1", "-an", "-f", "mp4", "/dev/null"])
    run(["ffmpeg", "-v", "error", "-y", "-i", src, *common, "-pass", "2", "-c:a", "aac", "-b:a", "96k",
         "-movflags", "+faststart", out])
    print(out, f"{os.path.getsize(out) / 2**20:.1f} MiB ({kbps} kbps video)")


STAGES = {"scenes": stage_scenes, "separate": stage_separate, "voices": stage_voices, "mix": stage_mix,
          "film": stage_film}

if __name__ == "__main__":
    for s in (list(STAGES) if STAGE == "all" else [STAGE]):
        STAGES[s]()
