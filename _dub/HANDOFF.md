# maqsudjon.com/dub: hand-off notes

The dubbing studio for the AIFU speaking assignment. Three options; the group picks one:

1. "Forrest Gump: AIFU Edition" (film): original English parody script, 52 lines, 4 scenes.
2. "The Wild Robot: AIFU Edition" (multfilm): original English parody script, 71 lines, 3 scenes. Roz is a robot English
   teacher on the island, the possum kids fake being sick to skip a test, Fink helps her name her first student.
3. "Kung Fu Panda: AIFU Edition" (multfilm, five people: Omina joined): original English parody script, 96 lines,
   4 scenes. Po wants English, not noodles; Oogway (the rector) names him the Dragon Warrior; the Five tell the legend of
   Tai Lung, the star student who wanted the answer key; at dinner Shifu brings the news; the answer key is blank.
   All the words are ours, only the timing follows the film's lip movements.

The group records the script over film clips in the browser, then the final dub is mixed from the approved takes.
Folders starting with `_` are not published by GitHub Pages, so this folder is repo-only.

## Parts

| Part | Where | Notes |
|---|---|---|
| Page | `dub/` (static, served at https://maqsudjon.com/dub/) | Vanilla JS. `noindex`, not in the sitemap. `data.js` (Gump), `data-robot.js` (robot) and `data-panda.js` (panda) are generated, do not edit by hand. A switch at the top picks the option; `?p=gump` / `?p=robot` / `?p=panda` links straight to one, the last choice is kept in localStorage `dub.project`. The chosen name (`dub.person`) is kept across options: in an option without that person (Omina in 1 and 2) the page says which options have her lines. |
| API | `_dub/worker/` → Cloudflare Worker `aifu-dub`, https://aifu-dub.maqsudjon-polatov.workers.dev | Free plan. KV `MEDIA` (id `d03a8798196d4872b09d938846b383e6`): `video/S1..S4` (Gump), `video/R1..R3` (robot) and `video/P1..P4` (panda) scene videos, `take/<id>` WAV takes. D1 `aifu-dub`: table `takes` (see `schema.sql`). Robot takes are stored with an `R` before the line id (`R1.01`), panda takes with a `P` (`P1.01`), so the scripts never share a line. |
| Group code | Worker secret `DUB_CODE` | Every route but `/api/health` needs it in `X-Dub-Key`. The owner has it. Change: `npx wrangler secret put DUB_CODE`. |
| Tools | `_dub/tools/` | `build.py`: the rehearsal-video builder, with the Gump script v2 and line timings (`SCENES`). `robot.py` / `panda.py`: the robot and panda scripts, roles and card texts; every tool runs on them with `DUB_PROJECT=robot` / `DUB_PROJECT=panda`. `web_export.py`: clean scene videos + `scenes.json`. `make_data.py <project>`: writes the page data and holds each option's `cast` (who says which role). `transcribe.py`: faster-whisper word timings. |

Cast (in `make_data.py`), Gump: Maqsudjon = Forrest (narrator); Mubina = Young Forrest; Jasmina = Jenny + bus driver;
Javohir = Bubba + bus boys + bullies. Robot: Jasmina = Roz (21 lines); Mubina = Pinktail + weasel 3 (15);
Maqsudjon = Fink + possum kid 2, weasel 2, animal 2 (18); Javohir = Brightbill + possum kid 1, weasel 1, beaver, squirrel,
animal 1 (17). Panda (5 people): Maqsudjon = Po (31 lines); Javohir = Shifu + Tai Lung (18); Jasmina = Tigress (14);
Mubina = Viper + Mantis + Crane (15); Omina = Oogway + Mr. Ping + Monkey (18). Omina's colour is `#c7a4ff`.
The colours in `robot.py` / `panda.py` `ROLE` follow the same people. Moving a role only needs `make_data.py` → the page
data; takes stay attached to line ids.

## Deploy

- Page: branch → PR to `main` → squash merge. GitHub Pages (legacy build, Jekyll) serves `main`.
  Bump the `?v=` query strings in `dub/index.html` when `app.js`, `app.css` or `data.js` change.
- Worker: `cd _dub/worker && npx wrangler deploy` (account id is in `wrangler.toml`).
- Scene videos (only if the edit changes): `[DUB_PROJECT=robot] python3 -I _dub/tools/web_export.py <clips_dir> <out_dir>`, then for each scene
  `npx wrangler kv key put video/S1 --namespace-id d03a8798196d4872b09d938846b383e6 --path S1.mp4 --metadata '{"size":<bytes>}' --remote`
  (robot: `video/R1..R3`, panda: `video/P1..P4`), bump that project's `version` in `make_data.py` (it is the browser cache key) and
  regenerate the data: `python3 -I _dub/tools/make_data.py gump <out_dir>/scenes.json dub/data.js`, `... robot ... dub/data-robot.js`
  or `... panda ... dub/data-panda.js`.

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

YouTube sources and in/out points (seconds), all letterboxed 2.35:1. Gump, in `clips/`:
S1 `vdtqSaJO-iM` 0.5–46.0; S2 `rwkj2h0glnM` 9.5–148.5 (30 fps with duplicate frames, `decimate=cycle=5`);
S3 `bSMxl1V8FSg` 0–105.0; S4 `H1nA1wanH2s` 21.0–34.9 + 38.75–52.3 + 77.4–117.2 (0.6 s dissolve before the last part).

Robot, in `clips/robot/` (file names are the YouTube ids), official clips from Universal Pictures, Movieclips and IMDb:
R1 `EJHR3fDhHJ8` 40.5–71.0 + 139.5–251.2 (0.5 s dissolve); R2 `_oyST-hoZNE` 22.3–166.85;
R3 `ZWL5uCJSgWA` 0–68.85, with the film's title card (64.06–65.61) covered by the frame before it (`freeze` in `robot.py`)
and the "in theaters" card after 68.9 left out. Checked, not used: `MUUhZoaU080` (swim lesson, 30 fps), `itG_qwvWP3A`
(same scene with a TV watermark), `-AZcmx7bGmw` ("I could use a boost").

Panda, in `clips/panda/` (file names are the YouTube ids; 1080p AV1, picture cropped `1900:808:10:136`, which also drops the
Movieclips logo in the bottom bar), official clips from Movieclips and Rotten Tomatoes Family (Fandango):
P1 `-AU9Qov6-JI` (fireworks chair) 0–56.56 + 62.73–130.34 + 136.76–152.11 + 164.50–176.20 (short dissolves);
P2 `_7DVsN761n0` (the legend) 42.71–135.47 + 170.40–194.60 (end card from 194.9);
P3 `0_1NU60qHWs` (dinner) 0–150.70 (end card from 151.1); P4 `rHvCQEr_ETk` (the secret) 3.67–38.66 + 120.41–166.00.
Downloaded, not used: `STqJ_Up4iFg` (the dream, Po's narration only). The file `-AU9Qov6-JI.mp4` starts with a dash:
use `./-AU9Qov6-JI.mp4` on the command line.

## Rehearsal video (local only, not in git)

Original audio with our lines as subtitles, title cards per scene: Gump 6:20 (`forrest-gump-aifu-mashq*.mp4`), robot 6:16
(`the-wild-robot-aifu-mashq*.mp4`), panda 8:41 (`kung-fu-panda-aifu-mashq*.mp4`); at the repo root, git-ignored locally. The owner shares the 480p phone copies with the group.
`[DUB_PROJECT=robot] python3 -I _dub/tools/build.py <clips_dir> <work_dir> <out.mp4>` (needs Pillow). `<work_dir>` caches every
piece as `.mkv`: delete one piece (e.g. `card_outro.mkv`) to re-render only that piece; use a separate `<work_dir>` per project.
Phone copy: two-pass x264 `-b:v 520k`, `scale=854:480`, AAC 96k, `+faststart`.

## Status

- 2026-12-11: studio live; the owner kept the cast above and sent the group the link and code. The rehearsal video's last card now
  points to maqsudjon.com/dub (it used to say "send files on Telegram").
- 2026-12-11: option 2, The Wild Robot, added next to Gump (script, rehearsal video, scene videos, switch on the page).
  The group is choosing between the two; the cast above is a proposal they can swap.
- 2026-12-11: option 3, Kung Fu Panda, added for five people (Omina joined the group: 2 boys, 3 girls). Omina has no role in
  options 1 and 2 yet. The owner's call: if the group picks Gump or Robot, give Omina lines in that option then (move roles
  in `make_data.py`; ask the owner about lines someone already recorded). Nothing to do before the choice.
- 2026-12-13: the group chose Gump and recorded all 52 lines with the four-person cast above (Omina has no Gump lines and is
  not in the credits). Final film made with `final_mix.py` (see "Final film"); the owner has the files.
- Next: only if the group asks for changes (a line re-recorded: pull it, delete `<work_dir>/_voices_tmp/<line>*` and rerun
  from `voices`).

## Final film (Gump)

One continuous film: no rehearsal cards or labels, scenes joined by short dips to black, the film's music and effects
kept with the original dialogue taken out, only our voices. Title over the first shot, end credits (voice cast, the
footage credit, the film's run-scene score under them). 1080p, with and without English subtitles in the lower black bar.

```bash
python -I _dub/tools/final_mix.py all clips <takes_dir> <work_dir> . --model <models>/UVR-MDX-NET-Voc_FT.onnx
```

- `<takes_dir>`: `<line>.wav` (newest approved take per line, pulled as above) and `takes.json` (`{line: take row}`, needs `vt0`).
- Needs Python with numpy, onnxruntime, faster-whisper (model `small.en`) and Pillow; `ffmpeg` and `rubberband` on PATH.
- Model (not in git): `UVR-MDX-NET-Voc_FT.onnx` from the Ultimate Vocal Remover public models
  (github.com/TRvlvr/model_repo, release `all-public-models`), 66,762,490 bytes,
  sha256 `534b2070fcc7df514b13ef660dc8cbb328679c2374d04354a5c42bb14ecce111`. `separate.py` runs it with onnxruntime
  (n_fft 7680, 3072 bins, 256 frames, half-overlapping chunks, sign-flip averaging); about 10 min for the four scenes.
- Stages (each cached in `<work_dir>`; `final_mix.py <stage> ...` reruns one): `scenes` (1920x816 picture and original
  audio, the studio's edit) → `separate` (two passes; whisper finds no words left in the music) → `voices` (denoise with a
  profile from each take's own quiet part, de-ess, compress, tone matched between people, level matched to the original
  line, each span started where the actor starts and fitted to the actor's length within 0.83–1.18 after trimming long
  pauses; report in `<work_dir>/voices.json`) → `mix` (music ducked 3 dB under voices; each scene turned as a whole so
  our voices sit at the same level everywhere, since the four clips come from uploads up to 10 dB apart) → `film`
  (-16 LUFS, peaks limited; only a few loud effects in S3 are touched).
- Output at the repo root, git-ignored locally: `forrest-gump-aifu-edition.mp4` and `...-subtitles.mp4` (6:07, 1080p,
  about 225 MB each), `.srt`, `...-telefon.mp4` (960x540 with subtitles, 28.5 MiB, fits a 30 MB message).
- Checks run on the 2026-12-13 cut: 54 of the 56 pieces start on the actor's start (as recorded they were off by 0.36 s,
  median); two start 0.2 s and 0.4 s later so that no two voices overlap (0.03 s left in one place); no word cut; whisper
  reads 87 % of the script words from the finished mix (music in); each scene's picture and sound sit within one frame
  of the timeline.

## Local development

```bash
cd _dub/worker && printf 'DUB_CODE=localtest\nALLOWED_ORIGINS=http://localhost:8000\n' > .dev.vars
npx wrangler d1 execute aifu-dub --local --file schema.sql
npx wrangler dev --local --port 8787 --ip 127.0.0.1      # load videos with: wrangler kv key put ... --binding MEDIA --local
python3 -m http.server 8000 --bind 127.0.0.1             # from the repo root
```

Open http://localhost:8000/dub/?api=http://127.0.0.1:8787&fakemic=1 (`api` and `fakemic` only work on localhost;
`fakemic` replaces the microphone with a test tone).
