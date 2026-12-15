"""Export clean scene videos (no subtitles, no cards) and the line timings for maqsudjon.com/dub.

Usage: [DUB_PROJECT=robot] python -I web_export.py <clips_dir> <out_dir>
Writes <out_dir>/S1.mp4 .. S4.mp4 (R1.. for robot; 960x408, H.264 + AAC) and <out_dir>/scenes.json.
Line times are scene-local seconds in these files (same edit as the rehearsal video).
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CLIPS, OUT_DIR = sys.argv[1], sys.argv[2]
os.makedirs(OUT_DIR, exist_ok=True)
sys.argv = ["build.py", CLIPS, os.path.join(OUT_DIR, "_build_tmp"), "/dev/null"]
import build  # noqa: E402  (SCENES, seg_layout, to_out, events)

FPS = build.FPS
VW, VH = build.TEXT.get("web_size", (960, 408))      # the studio's scene videos (16:9 clips: 960x540)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED:", " ".join(cmd)[:300]); print(r.stderr[-2500:]); sys.exit(1)
    return r.stderr


def graph(sc, length):
    xf = sc.get("xfade", [0.0] * len(sc["segs"]))
    tail = build.pic_filter(sc, VW, VH)
    p = []
    for i, (a, b) in enumerate(sc["segs"]):
        p += build.seg_video(sc, i, tail)
        p.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,aresample=48000[a{i}]")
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
    p.append(f"[{cv}]fade=t=in:st=0:d={fin},fade=t=out:st={length-fout:.3f}:d={fout},format=yuv420p[vout]")
    p.append(f"[{ca}]afade=t=in:st=0:d={fin},afade=t=out:st={length-fout:.3f}:d={fout}[aout]")
    return ";".join(p)


scenes = []
for idx, sc in enumerate(build.SCENES, 1):
    ev, length = build.events(sc)
    name = f"{build.TEXT['vid']}{idx}"
    raw = os.path.join(OUT_DIR, f"_{name}_raw.mkv")
    out = os.path.join(OUT_DIR, f"{name}.mp4")
    if not (os.path.exists(out) and os.path.getsize(out) > 0):
        run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(CLIPS, sc["src"]),
             "-filter_complex", graph(sc, length), "-map", "[vout]", "-map", "[aout]", "-t", f"{length:.3f}",
             "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-maxrate", "1100k", "-bufsize", "2200k",
             "-profile:v", "main", "-pix_fmt", "yuv420p", "-r", FPS, "-g", "48",
             "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", raw])
        m = run(["ffmpeg", "-hide_banner", "-i", raw, "-vn", "-af",
                 "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
        js = json.loads(m[m.rfind("{"):m.rfind("}") + 1])
        ln = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
              f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:"
              f"offset={js['target_offset']}:linear=true")
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:v", "copy", "-af", ln + ",aresample=48000",
             "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out])
        os.remove(raw)
    lines = []
    for cue, role, vo, text, spans in sc["lines"]:
        sp = []
        for s in spans:
            a, b, chunk = s[:3]
            sp.append({"s": round(build.to_out(sc, a), 3), "e": round(build.to_out(sc, b), 3),
                       "t": chunk or text, "vo": bool(s[3] if len(s) > 3 else vo)})
        lines.append({"id": cue, "role": role, "vo": bool(vo), "text": text, "spans": sp})
    subs = [{"id": e["cue"], "s": round(e["s"], 3), "show": e["show"], "hide": e["hide"], "t": e["text"]} for e in ev]
    scenes.append({"key": name, "n": sc["n"], "title": sc["title"], "en": sc["en"],
                   "length": round(length, 3), "file": f"{name}.mp4", "bytes": os.path.getsize(out),
                   "lines": lines, "subs": subs})
    print(name, f"{length:.2f}s", f"{os.path.getsize(out)/1048576:.1f} MiB", len(lines), "lines")

json.dump({"scenes": scenes}, open(os.path.join(OUT_DIR, "scenes.json"), "w"), ensure_ascii=False, indent=1)
print("ok")
