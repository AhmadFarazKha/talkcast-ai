# TalkCast AI

**Script + portrait photo → a ready-to-render talking-video production package.**

TalkCast AI is the preparation and timing layer of a talking-head video
pipeline. Give it a presenter script and a portrait-photo reference, and it
produces sentence timings, SSML for a text-to-speech engine, timed SRT
subtitles, a viseme-lite mouth-shape timeline, and render-job manifests for
open lip-sync backends (SadTalker, Wav2Lip, MuseTalk).

> **Honest scope:** TalkCast does **not** synthesize voice and does **not**
> animate a face. A TTS engine renders the voice from the SSML, and a
> lip-sync GPU backend renders the talking head from the portrait + audio.
> TalkCast makes sure everything is timed, subtitled, and queued correctly
> before you spend GPU time. The demo video is a labeled pipeline
> walkthrough built from real output data — not a generated talking video.

![Sentence timing timeline](outputs/timeline.png)
![Real CLI output](outputs/cli_output.png)

Demo walkthrough: [`outputs/talkcast_demo.mp4`](outputs/talkcast_demo.mp4)
(18s, 1280×720 — labeled slides from real pipeline output).

## The problem

Every talking-avatar workflow (AI presenters, explainer videos, virtual
instructors) repeats the same glue work before any model runs: split the
script, guess how long each line takes, hand-write SSML breaks, time the
subtitles, and remember each lip-sync backend's command line and license.
Getting it wrong means re-rendering on a GPU. TalkCast does that glue work
deterministically, in pure Python, in milliseconds.

## Features

- **Sentence segmentation** with abbreviation/decimal protection
  (`Dr. Khan scored 3.5 points.` stays one sentence).
- **Speaking-time estimation** — words-per-minute model (default 150 wpm)
  plus punctuation pauses (comma 0.25s, semicolon/colon 0.35s, sentence end
  0.45–0.70s). Every number is reproducible from the documented model.
- **SSML generation** for TTS engines, with XML escaping, optional voice
  name, prosody rate, and `<break>` tags matching the timing map.
- **SRT subtitles** from the same timing map (sentence-level cues).
- **Viseme-lite timeline** (JSON + CSV): a grapheme-to-mouth-shape mapping
  (16 categories, e.g. `MBP_closed`, `TH_dental`, `W_rounded`, `REST`)
  distributed over word timings. Clearly an approximation for
  storyboarding / 2D rigs / sanity checks — not phoneme recognition.
- **Backend job manifests** for SadTalker, Wav2Lip, and MuseTalk with
  command templates, input requirements, and license notes.
- **Zero dependencies** — Python 3.10+ standard library only.

## Architecture

```mermaid
flowchart LR
    A[Script .txt] --> B[Segmentation<br/>timing.py]
    P[Portrait photo<br/>reference] --> F
    B --> C[Speaking-time model<br/>wpm + punctuation pauses]
    C --> D[SSML<br/>ssml.py]
    C --> E[SRT subtitles]
    C --> G[Viseme-lite timeline<br/>visemes.py]
    D --> H[TTS engine<br/>external - renders voice]
    H --> F[Backend job manifests<br/>backends.py]
    F --> I[SadTalker / Wav2Lip / MuseTalk<br/>external GPU - renders face]
    G -. preview / storyboard .-> I
```

## Measured results (sample script, this repo)

Run on `examples/sample_script.txt` (original presenter script) at 150 wpm:

| Metric | Value |
|---|---|
| Words | 112 |
| Sentences | 6 |
| Estimated duration | **50.60 s** (incl. punctuation pauses) |
| Viseme-lite events | 495 |
| Backend manifests | 3 (SadTalker, Wav2Lip, MuseTalk) |
| Tests | 13 unit tests, all passing (`python3 -m unittest`) |
| Demo video | 18.0 s, 1280×720, H.264 (verified with ffprobe) |

Sentence timings: S1 0.0–7.9s · S2 8.3–14.5s · S3 14.9–25.5s ·
S4 25.9–36.8s · S5 37.2–44.0s · S6 44.5–50.2s. Full detail in
`outputs/production_plan.json`, `outputs/subtitles.srt`, and
`outputs/viseme_timeline.csv`.

## Setup

No dependencies for the core tool. Python 3.10+.

**Windows (PowerShell):**

```powershell
git clone https://github.com/AhmadFarazKha/talkcast-ai.git
cd talkcast-ai
$env:PYTHONPATH = "src"
python -m talkcast examples\sample_script.txt --portrait portrait.jpg --out outputs
```

**Linux / macOS:**

```bash
git clone https://github.com/AhmadFarazKha/talkcast-ai.git
cd talkcast-ai
PYTHONPATH=src python3 -m talkcast examples/sample_script.txt \
    --portrait portrait.jpg --out outputs
```

Optional demo media (timeline PNG, CLI screenshot, walkthrough MP4) needs
Pillow and ffmpeg: `pip install Pillow`, then `python3 scripts/run_demo.py`.

## Usage

```bash
# From a file, custom speaking rate and TTS voice name
PYTHONPATH=src python3 -m talkcast my_script.txt \
    --portrait presenter.jpg --wpm 140 --voice en-US-AriaNeural --out outputs

# Or inline text
PYTHONPATH=src python3 -m talkcast --text "Hello world. This is TalkCast."
```

Outputs written to `--out`:

| File | Contents |
|---|---|
| `production_plan.json` | Sentences, timings, totals, honesty note |
| `script.ssml` | SSML for your TTS engine |
| `subtitles.srt` | Sentence-level timed subtitles |
| `viseme_timeline.json` / `.csv` | Mouth-shape events + legend |
| `backend_jobs.json` | SadTalker / Wav2Lip / MuseTalk job manifests |

Then: (1) send `script.ssml` to a TTS engine to get `voice.wav`,
(2) run one backend job on a GPU with your portrait + `voice.wav`,
(3) mux `subtitles.srt` into the result.

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## Backend credits and licenses

TalkCast only prepares jobs for these projects; it bundles none of their
code or weights. Always verify current terms upstream before commercial use.

| Backend | Project | License note |
|---|---|---|
| SadTalker | https://github.com/OpenTalker/SadTalker | Apache-2.0 code; verify checkpoint terms |
| Wav2Lip | https://github.com/Rudrabha/Wav2Lip | Research / non-commercial restrictions on released weights |
| MuseTalk | https://github.com/TMElyralab/MuseTalk | MIT code; verify model-weight terms |

Only animate faces you have the rights and consent to use, and disclose
AI-generated presenters where platform rules require it.

## Limitations

- Duration is a **model estimate**, not a measurement — real TTS voices
  vary by engine, voice, and prosody. Re-time subtitles from the actual
  audio (e.g. forced alignment) for broadcast-grade sync.
- Visemes come from **letters, not sounds**: silent letters, homographs,
  and non-English scripts will be wrong in places. English-oriented.
- Sentence segmentation is rule-based; unusual punctuation can split or
  merge lines unexpectedly.
- Backend command templates follow each project's public README
  conventions and may drift as those projects evolve; manifests are not
  executed or validated against a GPU here.
- No voice cloning, no face animation, no video rendering in this repo.

## Roadmap

- Forced-alignment re-timing from real TTS audio (word-level SRT/WebVTT).
- Optional phoneme dictionary (CMUdict) to upgrade viseme accuracy.
- Multi-speaker scripts with per-speaker voices and portraits.
- One-command runners for backends when a local GPU install is detected.
- WebVTT + ASS subtitle export with karaoke word highlighting.

## Author

**Ahmad Faraz Khan** — AI Engineer
GitHub: [@AhmadFarazKha](https://github.com/AhmadFarazKha)

## License

MIT — see [LICENSE](LICENSE). Backend projects keep their own licenses
(see credits above).
