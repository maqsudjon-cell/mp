# maqsudjon.com/dub: hand-off notes

The dubbing studio for the AIFU speaking assignment. Four options; the group recorded the first three, the fourth is
new (see Status):

1. "Forrest Gump: AIFU Edition" (film): original English parody script, 52 lines, 4 scenes.
2. "The Wild Robot: AIFU Edition" (multfilm): original English parody script, 71 lines, 3 scenes. Roz is a robot English
   teacher on the island, the possum kids fake being sick to skip a test, Fink helps her name her first student.
3. "Kung Fu Panda: AIFU Edition" (multfilm, five people: Omina joined): original English parody script, 96 lines,
   4 scenes. Po wants English, not noodles; Oogway (the rector) names him the Dragon Warrior; the Five tell the legend of
   Tai Lung, the star student who wanted the answer key; at dinner Shifu brings the news; the answer key is blank.
   All the words are ours, only the timing follows the film's lip movements.
4. "Rick and Morty: AIFU Edition" (multserial, five people: Jamshid joined, Omina is not in it): original English parody
   script, 111 lines, 3 scenes. Tomorrow is the family's English speaking exam: dinner with English fortune cookies;
   Rick's Meeseeks box, a tutor who does one English job and is gone (Summer wants top marks, Beth wants to think in
   English, Jerry cannot say "three"); on exam day Rick turns himself into a pickle to skip it, and Beth takes his
   antidote with her.

The group records the script over film clips in the browser, then the final dub is mixed from the approved takes.
Folders starting with `_` are not published by GitHub Pages, so this folder is repo-only.

## Parts

| Part | Where | Notes |
|---|---|---|
| Page | `dub/` (static, served at https://maqsudjon.com/dub/) | Vanilla JS. `noindex`, not in the sitemap. `data.js` (Gump), `data-robot.js` (robot), `data-panda.js` (panda) and `data-rick.js` (rick) are generated, do not edit by hand. A switch at the top picks the option; `?p=gump` / `?p=robot` / `?p=panda` / `?p=rick` links straight to one, the last choice is kept in localStorage `dub.project`, and a first visit opens the newest option. The chosen name (`dub.person`) is kept across options: in an option without that person (Omina in 1, 2 and 4; Jamshid in 1 to 3) the page says which options have their lines. Rick's scene videos are 16:9 (`[data-proj="rick"] .st-vid` in `app.css`), the others 2.35:1. |
| API | `_dub/worker/` → Cloudflare Worker `aifu-dub`, https://aifu-dub.maqsudjon-polatov.workers.dev | Free plan. KV `MEDIA` (id `d03a8798196d4872b09d938846b383e6`): `video/S1..S4` (Gump), `video/R1..R3` (robot), `video/P1..P4` (panda) and `video/M1..M3` (rick) scene videos, `take/<id>` WAV takes. D1 `aifu-dub`: table `takes` (see `schema.sql`). Robot takes are stored with an `R` before the line id (`R1.01`), panda takes with a `P` (`P1.01`), rick takes with an `M` (`M1.01`), so the scripts never share a line. |
| Group code | Worker secret `DUB_CODE` | Every route but `/api/health` needs it in `X-Dub-Key`. The owner has it. Change: `npx wrangler secret put DUB_CODE`. |
| Tools | `_dub/tools/` | `build.py`: the rehearsal-video builder, with the Gump script v2 and line timings (`SCENES`). `robot.py` / `panda.py` / `rick.py`: the robot, panda and rick scripts, roles and card texts; every tool runs on them with `DUB_PROJECT=robot` / `panda` / `rick`. `web_export.py`: clean scene videos + `scenes.json`. `make_data.py <project>`: writes the page data and holds each option's `cast` (who says which role). `transcribe.py`: faster-whisper word timings. `pull_takes.py`, `final_mix.py`, `separate.py`: the final films (see "Final films"). `program.py`: the three films joined into one class film (see "Class film"). |

Cast (in `make_data.py`), Gump: Maqsudjon = Forrest (narrator); Mubina = Young Forrest; Jasmina = Jenny + bus driver;
Javohir = Bubba + bus boys + bullies. Robot: Jasmina = Roz (21 lines); Mubina = Pinktail + weasel 3 (15);
Maqsudjon = Fink + possum kid 2, weasel 2, animal 2 (18); Javohir = Brightbill + possum kid 1, weasel 1, beaver, squirrel,
animal 1 (17). Panda (5 people): Maqsudjon = Po (31 lines); Javohir = Shifu + Tai Lung (18); Jasmina = Tigress (14);
Mubina = Viper + Mantis + Crane (15); Omina = Oogway + Mr. Ping + Monkey (18). Omina's colour is `#c7a4ff`.
Rick and Morty (5 people, the owner's cast): Maqsudjon = Rick (32 lines); Javohir = Morty + Meeseeks: Rick's first one,
the friend at golf, two at home (23); Jasmina = Beth + Summer's Meeseeks, two at home (21); Mubina = Summer + Beth's and
Jerry's Meeseeks (19); Jamshid = Jerry + the principal + the waiter (16). Jamshid's colour is `#b6e35c`. The Meeseeks
are three roles (`X1`, `X2`, `X3`), one per person who voices them; the subtitle colour shows who.
The colours in `robot.py` / `panda.py` / `rick.py` `ROLE` follow the same people. Moving a role only needs `make_data.py` → the page
data; takes stay attached to line ids.

## Deploy

- Page: branch → PR to `main` → squash merge. GitHub Pages (legacy build, Jekyll) serves `main`.
  Bump the `?v=` query strings in `dub/index.html` when `app.js`, `app.css` or `data.js` change.
- Worker: `cd _dub/worker && npx wrangler deploy` (account id is in `wrangler.toml`).
- Scene videos (only if the edit changes): `[DUB_PROJECT=robot] python3 -I _dub/tools/web_export.py <clips_dir> <out_dir>`, then for each scene
  `npx wrangler kv key put video/S1 --namespace-id d03a8798196d4872b09d938846b383e6 --path S1.mp4 --metadata '{"size":<bytes>}' --remote`
  (robot: `video/R1..R3`, panda: `video/P1..P4`, rick: `video/M1..M3`), bump that project's `version` in `make_data.py` (it is the browser cache key) and
  regenerate the data: `python3 -I _dub/tools/make_data.py gump <out_dir>/scenes.json dub/data.js`, `... robot ... dub/data-robot.js`
  or `... panda ... dub/data-panda.js` or `... rick ... dub/data-rick.js`.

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

Rick and Morty, in `clips/rick/` (file names are the YouTube ids), official Adult Swim clips: 1920x1080, full 16:9 frames
with no letterbox, so the scenes have no `crop` and `build.pic_filter` fits them whole (black at the sides in the 2.35:1
rehearsal picture, 960x540 scene videos for the studio). The small "[adult swim]" mark in the corner stays.
M1 `L3q36R0eS00` (dinner, the cold open of S6E5) 0-66.45 (a subscribe card from 66.53);
M2 `l5wvqKcqL7c` (Meeseeks) 0-19.95 + 34.33-55.19 + 66.33-176.78, hard cuts at shot changes: the parts left out are a
montage of other episodes, and after 176.8 the clip turns violent;
M3 `_gRnvDRFYN4` (Pickle Rick) 3.55-190.17 (a "RATED TV-MA" badge covers the first 3.3 s; after 190.2 the clip goes on
with scenes we leave out). Downloaded, checked and deleted: `5yoH5G2SQbg`, `CWO5skS1MjQ`, `GnZlxQtUDLk`, `KQfJSSFfsek`,
`ah_WSxzN8v4`, `eAYmNMZkWlU` (crude, too few of the family, or the same Meeseeks scene).

## Rehearsal video (local only, not in git)

Original audio with our lines as subtitles, title cards per scene: Gump 6:20 (`forrest-gump-aifu-mashq*.mp4`), robot 6:16
(`the-wild-robot-aifu-mashq*.mp4`), panda 8:41 (`kung-fu-panda-aifu-mashq*.mp4`), rick 7:05
(`rick-and-morty-aifu-mashq*.mp4`); at the repo root, git-ignored locally. The owner shares the 480p phone copies with the group.
`[DUB_PROJECT=robot] python3 -I _dub/tools/build.py <clips_dir> <work_dir> <out.mp4>` (needs Pillow). `<work_dir>` caches every
piece as `.mkv`: delete one piece (e.g. `card_outro.mkv`) to re-render only that piece; use a separate `<work_dir>` per project.
Phone copy: two-pass x264 `-b:v 520k`, `scale=854:480`, AAC 96k, `+faststart`; a lower video rate for a longer video so
it stays under 30 MiB (rick: 440k).

## Status

- 2026-12-11: studio live; the owner kept the cast above and sent the group the link and code. The rehearsal video's last card now
  points to maqsudjon.com/dub (it used to say "send files on Telegram").
- 2026-12-11: option 2, The Wild Robot, added next to Gump (script, rehearsal video, scene videos, switch on the page).
  The group is choosing between the two; the cast above is a proposal they can swap.
- 2026-12-11: option 3, Kung Fu Panda, added for five people (Omina joined the group: 2 boys, 3 girls). Omina has no role in
  options 1 and 2 yet. The owner's call: if the group picks Gump or Robot, give Omina lines in that option then (move roles
  in `make_data.py`; ask the owner about lines someone already recorded). Nothing to do before the choice.
- 2026-12-13: the group chose Gump and recorded all 52 lines with the four-person cast above (Omina has no Gump lines and is
  not in the credits). Final film made with `final_mix.py` (see "Final films"); the owner has the files.
- 2026-12-15: by 2026-12-14 the group had also recorded every Robot (71) and Panda (96) line, each by the person cast for
  it (Omina only in Panda). Final films made for both. Gump was remade with the same, better mix (the music ducks deeper
  where it would cover words); the 2026-12-13 Gump files are kept next to it with that date in their names. Which film
  the group hands in is their call.
- 2026-12-15: the group shows all three in class: the three films joined into one film with an opening and a closing
  card (`program.py`, see "Class film"); the owner has the files.
- 2026-12-15: option 4, Rick and Morty, added for five people: Jamshid joined, Omina is not in it. The owner chose
  Rick (Maqsudjon) and Morty (Javohir); the rest of the cast is above. Script, rehearsal video, scene videos `M1..M3`
  in KV, the worker (accepts `M` line and video ids) and the page are live; a test take of `M1.04` went through the
  local worker end to end. The group records next.
- 2026-12-16: the owner's own room added at `dub/ad/` (see "The owner's own room"). The group's page got one small link
  to it; its code, worker, KV and D1 were not touched.
- 2026-12-17: the group recorded all 111 Rick and Morty lines (each by the person cast for it). Final film made
  (`final_mix.py --project rick`, see "Final films": 16:9 picture with the subtitles over it, a pad under the title
  and credits, the original's two censor bleeps taken out). Some lines were recorded in other words than the script;
  `rick.py` (so the page, `dub/data-rick.js?v=2`, and the subtitles) now has the words as recorded. The four films are
  joined into one class film (`aifu-edition-4-films`, see "Class film"), and the owner's interludes are cut into it
  in the private repository; the owner has the files.
- Next, for any of the four: only if the group asks for changes (a line re-recorded: pull the takes again, delete
  `<work_dir>/_voices_tmp/<line>*` (line id without the R/P/M) and rerun from `voices`, then `program.py`, then the
  interludes again).

## Final films

One continuous film per option: no rehearsal cards or labels, scenes joined by short dips to black, the film's music
and effects kept with the original dialogue taken out, only our voices. Gump: the title over the first shot. Robot,
Panda and Rick and Morty: a title card first (their first shots have dialogue at once) with the film's own music under
it. End credits (voice cast, the footage credit) over the film's music. 1080p, with and without English subtitles in the
lower black bar. Rick and Morty's clips are full 16:9 frames: its picture fills the 1920x1080 frame and the subtitles
sit over the picture (white, a thin black outline and a soft dark halo, narrower lines so they keep clear of the
"[adult swim]" mark in the corner: `pic` in `PROJECTS`, `SUB_H`/`SUB_Y` in `final_mix.py`). Its scenes have no score
(dialogue scenes of a TV show: the music stem is room tone and a ringtone), so its title card and credits have a quiet
pad made by `pad_take` instead (four slow chords, Am(add9) Fmaj9 Cadd9 G6, at the other films' bed levels).

```bash
DUB_KEY=<group code> python3 -I _dub/tools/pull_takes.py gump <takes_dir>      # or robot / panda / rick
python -I _dub/tools/final_mix.py all clips <takes_dir> <work_dir> . --model <models>/UVR-MDX-NET-Voc_FT.onnx
python -I _dub/tools/final_mix.py all clips/robot <takes_dir> <work_dir> . --project robot --model <...>
python -I _dub/tools/final_mix.py all clips/panda <takes_dir> <work_dir> . --project panda --model <...>
python -I _dub/tools/final_mix.py all clips/rick <takes_dir> <work_dir> . --project rick --model <...>
```

- `pull_takes.py` writes the newest approved take per line (`<line>.wav`; robot, panda and rick lines are `R1.01`,
  `P1.01`, `M1.01`) and `takes.json` (`{line: take row}`, with `vt0`), and checks each WAV. Use one `<takes_dir>` and
  one `<work_dir>` per project.
- Needs Python with numpy, onnxruntime, faster-whisper (model `small.en`) and Pillow; `ffmpeg` and `rubberband` on PATH.
- Model (not in git): `UVR-MDX-NET-Voc_FT.onnx` from the Ultimate Vocal Remover public models
  (github.com/TRvlvr/model_repo, release `all-public-models`), 66,762,490 bytes,
  sha256 `534b2070fcc7df514b13ef660dc8cbb328679c2374d04354a5c42bb14ecce111`. `separate.py` runs it with onnxruntime
  (n_fft 7680, 3072 bins, 256 frames, half-overlapping chunks, sign-flip averaging); about 10 min per film.
- Stages (each cached in `<work_dir>`; `final_mix.py <stage> ...` reruns one):
  - `scenes`: 1920x816 picture (rick: 1920x1080) and original audio, the studio's edit.
  - `separate`: two passes; whisper finds no words left in the music.
  - `voices`: denoise with a profile from each take's own quiet part, de-ess, compress, tone matched between people,
    level matched to the original line (the tone below 400 Hz is matched only among voices of the same range,
    `LOW_VOICES`, measured from the takes' pitch). Each span is cut out of its take in the middle of the pause before the next
    one (the quietest 0.1 s stretch, so a short gap inside a phrase is not taken for a pause), started where the actor
    starts and fitted to the actor's length within 0.80-1.18 after trimming long pauses. A line may start up to 0.4 s
    later (off screen 0.8 s) so that no two voices overlap. Printed for checking: sound that no piece holds, a piece with
    no speech, two pieces of a line holding the same sound. A take of short shouts whose words whisper put in the wrong
    place is set on its bursts of speech (P1.08). When whisper's times break down (one word stretched over seconds:
    M3.26 "you" over 0-5.9 s, the first half of the line not heard) the take is heard again from just before its
    speech. Report in `<work_dir>/voices.json`.
  - `mix`: music and effects ducked 3 dB under our voices, and up to 9 dB where they would come within 12 dB of the
    voice in the speech band (300-4000 Hz). Our voices keep their level in the scenes' fades. Each scene is turned as a
    whole so the voices sit at the same level everywhere (the clips come from uploads up to 10 dB apart). A censor
    bleep of the original (a 1 kHz tone over a swear word: rick M1 at 21.2 s and M3 at 185.4 s, under our lines 1.06 and
    3.48) is taken out of the music and effects (`bleeps` in `PROJECTS`, `notch`).
  - `film`: -16 LUFS, peaks limited under -1.5 dBTP (the sound is rebuilt on every run); title, cards and subtitles are
    drawn with Pillow. Per project (`PROJECTS` in `final_mix.py`): title over the first shot or a card, and the music
    under the title and the credits (scene, from, dB), taken where whisper hears no voice left in the music, or the
    pad.
- Output at the repo root, git-ignored locally (`.git/info/exclude`): `<name>.mp4`, `<name>-subtitles.mp4`, `<name>.srt`
  and `<name>-telefon.mp4` (960x540 with subtitles, two-pass x264, under 30 MiB so it fits a phone message). Names:
  `forrest-gump-aifu-edition` (6:07), `the-wild-robot-aifu-edition` (6:11), `kung-fu-panda-aifu-edition` (8:33),
  `rick-and-morty-aifu-edition` (7:00).

Checks on the 2026-12-15 cuts (Rick and Morty: 2026-12-17):

| | Gump | Robot | Panda | Rick and Morty |
|---|---|---|---|---|
| Pieces (spans of lines) | 56 | 111 | 154 | 197 |
| Start as recorded, off from the actor by (median); all now start with the actor | 0.36 s | 0.30 s | 0.40 s | 0.33 s |
| Started later so that voices don't overlap; overlap left | 2; 0.03 s once | 5; none | 13; none | 32; 0.08 s once (two pieces of one Rick take) |
| Speaking time with the music within 6 dB of the voice, worst scene | S3 11 % (19.6 % in the 12-13 cut) | R1 8 % | P4 3 % | M2 0.4 % (no score) |
| Script words whisper reads from the finished film, music in | 86 % (87 % for the 12-13 cut) | 82 % | 84 % | 82 % |
| Picture against sound, per scene | within 17 ms | within 13 ms | within 10 ms | within 11 ms |
| Loudness, true peak | -16.1 LUFS, -1.6 dBTP | -16.5 LUFS, -1.2 dBTP | -16.7 LUFS, -1.8 dBTP | -16.0 LUFS, -1.4 dBTP |

Whisper's reading moves a few points from run to run (it reads Gump's S2 differently when the whole scene is given at
once); short windows of the disputed stretch read the same in both Gump cuts. Robot's lowest scene, R3 (71 %), is mostly
numbers and names whisper writes another way ("0 0 0 1", "bright bill"). Subtitles: no overlaps, each leaves by the
middle of its scene's fade.

Rick and Morty: Rick and Morty's dialogue is fast, so more lines start a little later (at most 0.4 s) to keep voices
apart. Where only the original actors spoke (none of our pieces playing), what is left of them is 32 dB (M1), 38 dB
(M2) and 55 dB (M3) under our voices. Some of Jamshid's lines were recorded in other words than the script (2.34 "Wow,
make yourself comfortable, because I'm stuck!", 2.46, 2.43, 2.48, 2.30) and a few small words were added or changed
(1.08, 1.11, 1.14, 2.21 "More wine?", 2.24, 3.12 "Boom!"): `rick.py` now has the words as recorded (heard by whisper
small.en and large-v3-turbo alike), so the subtitles and the page match the voices. The subtitles of 3.11 and of the
first span of 3.12 mark where the fourth interlude is cut into the class film (the private repository finds its places
by the subtitles): keep their words.

## Class film (all four in one)

The four films in a row, to show in class: an opening card ("AIFU Edition", the four films, the course), Forrest Gump,
The Wild Robot, Kung Fu Panda, Rick and Morty, then a closing card ("Thank you for watching!", the six names, the
footage of all four). 27:49, 1080p, a chapter per film. (Until 2026-12-17 it was three films, `aifu-edition-3-films`,
20:53; those files are still at the repo root.)

```bash
python -I _dub/tools/program.py . clips <gump_work_dir> <robot_work_dir> <panda_work_dir> <rick_work_dir>
```

- Made from the finished films, so rerun it after any film is remade. The picture comes from `<name>.mp4` and
  `<name>-subtitles.mp4`, the sound from each `<work_dir>/film/film_audio.wav` (not the mp4's AAC). Every piece is cut
  to whole frames (2002 samples per frame), so each scene keeps its film's sync. Its own files go to
  `<rick_work_dir>/program/` (the last work dir).
- Each film runs up to its cast card. The cast card of every film but the last is held 2 s and fades out, then 1 s of
  black before the next film's own opening. Each film's last card (the footage credit) is left out, because the closing
  card names all four.
- The last film's (Rick and Morty's) cast card dissolves into the closing card, and its credits music keeps playing
  under it: a longer cut of the same music at the film's level, lined up on the film's own (the film's limiter delays
  its sound 3 ms). Rick and Morty's is the pad, so the programme ends on the chord it began the credits with.
- Opening card music: Gump's running theme (S3 from 72 s), held tones only, at the level of the films' title beds.
- Output at the repo root, git-ignored locally:
  - `aifu-edition-4-films.mp4`
  - `aifu-edition-4-films-subtitles.mp4` (the one the interludes are cut into, see below)
  - `aifu-edition-4-films.srt` (408 subtitles)
  - `aifu-edition-4-films-preview.mp4` (110 s, 960x540, 8 MiB for a phone message): the opening, the
    three joins and the ending.

Checks on the 2026-12-17 build:

- Each cut lands on a clean cast card: 0.01-0.04 of 255 from it, while the last card is 6-8 away.
- Rick and Morty's longer credits music matches the film's own to -79 dB.
- Every scene's sound is where its film has it (within 0.4 ms). Its picture is off by the same few ms as in its film
  (within 17 ms; a held frame matches several, so a single reading can be further off).
- -16.3 LUFS, -1.2 dBTP. No clicks at the joins.
- Subtitles appear only in the `-subtitles` file.

## The owner's own room (dub/ad)

https://maqsudjon.com/dub/ad/ is a second, separate studio: short interludes for the class film that only the owner records.
It opens with his own code, and without it the page shows nothing: the words, the pictures and the sound come from its
API. What the interludes are is a surprise for the class, so their texts and sources are not in this public repository but
in the private one, `maqsudjon-cell/dub-ads` (on the Mac: `~/Downloads/dub-ads`; its README says how to change them, how
to make the final mix and how to cut them into the class film).

| Part | Where |
|---|---|
| Page | `dub/ad/` (`index.html`, `ad.js`, `ad.css`). Uses `dub/app.css` and `dub/rec-worklet.js`; nothing else is shared with the group's studio. Its own localStorage keys (`dubad.*`) and cache (`dubad-media-v1`). Bump `?v=` in its `index.html` when a file changes. |
| API | `_dub/ad-worker/` → Worker `aifu-dub-ad`, its own KV (`aifu-dub-ad-media`) and D1 (`aifu-dub-ad`). Deploy: `cd _dub/ad-worker && npx wrangler deploy`. |
| Code | Worker secret `AD_CODE`; the owner has it, and `~/Downloads/dub-ads/.code` on his Mac. Not the group code. |

Local run: `.dev.vars` in `_dub/ad-worker` with `AD_CODE="test-code-1234"` and `ALLOWED_ORIGINS="http://127.0.0.1:8010"`,
`wrangler dev --local --port 8788`, then http://127.0.0.1:8010/dub/ad/?api=http://127.0.0.1:8788&fakemic=1.

Order for the class: every film finished → `program.py` joins them → the interludes are cut into that joined film
(`final.py insert` in the private repository; it finds its places by the subtitles, so `.srt` files matter).

## Local development

```bash
cd _dub/worker && printf 'DUB_CODE=localtest\nALLOWED_ORIGINS=http://localhost:8000\n' > .dev.vars
npx wrangler d1 execute aifu-dub --local --file schema.sql
npx wrangler dev --local --port 8787 --ip 127.0.0.1      # load videos with: wrangler kv key put ... --binding MEDIA --local
python3 -m http.server 8000 --bind 127.0.0.1             # from the repo root
```

Open http://localhost:8000/dub/?api=http://127.0.0.1:8787&fakemic=1 (`api` and `fakemic` only work on localhost;
`fakemic` replaces the microphone with a test tone).
