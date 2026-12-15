"""Pull the newest approved take of every line of one project, for final_mix.py: <out_dir>/<line>.wav + takes.json
({line: take row}, with vt0). Takes of robot, panda and rick lines are named R1.01 / P1.01 / M1.01; Gump's have no prefix.

    DUB_KEY=<group code> python3 -I pull_takes.py gump|robot|panda|rick <out_dir>

Uses the studio API with the group code (the same as the page); the wrangler D1/KV commands in HANDOFF.md do the
same with the owner's Cloudflare login. Every take is checked: 16-bit mono 48 kHz WAV, the size and length the
API lists."""
import io
import json
import os
import sys
import time
import urllib.request
import wave

API = "https://aifu-dub.maqsudjon-polatov.workers.dev/api/takes"
project, out = sys.argv[1], sys.argv[2]
key = os.environ.get("DUB_KEY", "").strip()
if not key:
    sys.exit("set DUB_KEY to the group code")
mine = {"gump": lambda l: not l.startswith(("R", "P", "M")), "robot": lambda l: l.startswith("R"),
        "panda": lambda l: l.startswith("P"), "rick": lambda l: l.startswith("M")}[project]


def get(url):
    req = urllib.request.Request(url, headers={"X-Dub-Key": key, "User-Agent": "dub-final/1"})
    return urllib.request.urlopen(req, timeout=60).read()


rows = json.loads(get(API))["takes"]           # approved takes only (status 'ok'), oldest first
pick = {}
for r in rows:
    if mine(r["line"]) and (r["line"] not in pick or r["created"] > pick[r["line"]]["created"]):
        pick[r["line"]] = r
os.makedirs(out, exist_ok=True)
bad = []
for line, r in sorted(pick.items()):
    data = get(f"{API}/{r['id']}/audio")
    w = wave.open(io.BytesIO(data))
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    if not (ch == 1 and sw == 2 and sr == 48000 and len(data) == r["bytes"] and abs(n / sr - r["dur"]) < 0.05):
        bad.append((line, ch, sw, sr, len(data), r["bytes"], round(n / sr, 2), r["dur"]))
    with open(os.path.join(out, f"{line}.wav"), "wb") as f:
        f.write(data)
with open(os.path.join(out, "takes.json"), "w") as f:
    json.dump(pick, f, indent=1)
newest = max((r["created"] for r in pick.values()), default=0) / 1000
print(f"{project}: {len(pick)} takes saved to {out}; newest {time.strftime('%Y-%m-%d %H:%M', time.localtime(newest))};"
      f" format problems: {bad or 'none'}")
