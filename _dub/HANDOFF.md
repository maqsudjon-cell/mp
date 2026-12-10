# maqsudjon.com/dub: hand-off notes

The dubbing studio for the AIFU speaking assignment, "Forrest Gump: AIFU Edition". The group records an original
English parody script (52 lines, 4 scenes) over film clips, then the final dub is mixed from the approved takes.
Folders starting with `_` are not published by GitHub Pages, so this folder is repo-only.

## Parts

| Part | Where | Notes |
|---|---|---|
| Page | `dub/` (static, served at https://maqsudjon.com/dub/) | Vanilla JS. `noindex`, not in the sitemap. `data.js` is generated, do not edit by hand. |
| API | `_dub/worker/` → Cloudflare Worker `aifu-dub`, https://aifu-dub.maqsudjon-polatov.workers.dev | Free plan. KV `MEDIA` (id `d03a8798196d4872b09d938846b383e6`): `video/S1..S4` scene videos, `take/<id>` WAV takes. D1 `aifu-dub`: table `takes` (see `schema.sql`). |
| Group code | Worker secret `DUB_CODE` | Every route but `/api/health` needs it in `X-Dub-Key`. The owner has it. Change: `npx wrangler secret put DUB_CODE`. |
| Tools | `_dub/tools/` | `build.py`: script v2 with line timings (`SCENES`) and the rehearsal-video builder. `web_export.py`: clean scene videos + `scenes.json`. `make_data.py`: writes `dub/data.js`, holds the `CAST` (who says which role). `transcribe.py`: faster-whisper word timings. |

Cast (in `make_data.py`): Maqsudjon = Forrest (narrator); Mubina = Young Forrest; Jasmina = Jenny + bus driver;
Javohir = Bubba + bus boys + bullies. Moving a role only needs `make_data.py` → `dub/data.js`; takes stay attached to line ids.

## Deploy

- Page: branch → PR to `main` → squash merge. GitHub Pages (legacy build, Jekyll) serves `main`.
  Bump the `?v=` query strings in `dub/index.html` when `app.js`, `app.css` or `data.js` change.
- Worker: `cd _dub/worker && npx wrangler deploy` (account id is in `wrangler.toml`).
- Scene videos (only if the edit changes): `python3 -I _dub/tools/web_export.py <clips_dir> <out_dir>`, then for each scene
  `npx wrangler kv key put video/S1 --namespace-id d03a8798196d4872b09d938846b383e6 --path S1.mp4 --metadata '{"size":<bytes>}' --remote`,
  regenerate `dub/data.js` and bump `VERSION` in `make_data.py` (it is the browser cache key).

## How a take is stored

The page records 16-bit mono WAV in the browser (AudioWorklet, no echo cancellation, no AGC), from 3 s before the line to
1.2 s after it, while the scene video plays muted. Pressing "Tasdiqlash" uploads it; that upload is the approval.
`vt0` is the scene-video time of the WAV's first sample (audio clock mapped to the video clock), so a take can be placed
on the picture without guessing. The newest `status='ok'` take of a line wins. Flags (`flag`, `note`) mark "please redo".

Pull the approved takes for the final mix (uses the owner's wrangler login, no group code needed):

```bash
npx wrangler d1 execute aifu-dub --remote --json --command "SELECT id, line, person, created, vt0, rate, dur, flag FROM takes WHERE status='ok' ORDER BY line, created"
npx wrangler kv key get take/<id> --namespace-id d03a8798196d4872b09d938846b383e6 --remote > <line>.wav
```

Scene-video time equals the rehearsal scene-local time (`build.py` `seg_layout` / `to_out`), so the takes line up with the
same edit used for the rehearsal video.

## Footage (not in git)

YouTube sources and in/out points (seconds), all letterboxed 2.35:1:
S1 `vdtqSaJO-iM` 0.5–46.0; S2 `rwkj2h0glnM` 9.5–148.5 (30 fps with duplicate frames, `decimate=cycle=5`);
S3 `bSMxl1V8FSg` 0–105.0; S4 `H1nA1wanH2s` 21.0–34.9 + 38.75–52.3 + 77.4–117.2 (0.6 s dissolve before the last part).

## Rehearsal video (local only, not in git)

Original audio with our lines as subtitles, title cards per scene, 6:20. The owner shares the 480p phone copy with the group.
`python3 -I _dub/tools/build.py <clips_dir> <work_dir> <out.mp4>` (needs Pillow). `<work_dir>` caches every piece as `.mkv`:
delete one piece (e.g. `card_outro.mkv`) to re-render only that piece. Phone copy: two-pass x264 `-b:v 520k`, `scale=854:480`, AAC 96k, `+faststart`.

## Status

- 2026-12-11: studio live; the owner kept the cast above and sent the group the link and code. The rehearsal video's last card now
  points to maqsudjon.com/dub (it used to say "send files on Telegram").
- Next: wait for approved takes, then the final mix below.

## Final video plan

One continuous film: no rehearsal cards or labels, smooth transitions between scenes, the film's music and effects
kept (dialogue removed with Demucs), only our voices. Short opening title, end credits. 1080p, with and without English subtitles.

## Local development

```bash
cd _dub/worker && printf 'DUB_CODE=localtest\nALLOWED_ORIGINS=http://localhost:8000\n' > .dev.vars
npx wrangler d1 execute aifu-dub --local --file schema.sql
npx wrangler dev --local --port 8787 --ip 127.0.0.1      # load videos with: wrangler kv key put ... --binding MEDIA --local
python3 -m http.server 8000 --bind 127.0.0.1             # from the repo root
```

Open http://localhost:8000/dub/?api=http://127.0.0.1:8787&fakemic=1 (`api` and `fakemic` only work on localhost;
`fakemic` replaces the microphone with a test tone).
