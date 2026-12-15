"""Run the TalkCast pipeline on the sample script and render demo media.

Outputs (in outputs/): production plan JSON, SSML, SRT, viseme timeline
JSON/CSV, backend jobs JSON, timeline.png, cli_output.png and
talkcast_demo.mp4. The MP4 is a labeled pipeline walkthrough built from
real output data - it is NOT a generated talking video, and TalkCast
does not synthesize voice or animate a face.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from talkcast.cli import build_package, write_package  # noqa: E402

OUT = ROOT / "outputs"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
BG, FG, MUTED, ACCENT = (18, 22, 33), (240, 244, 248), (160, 170, 185), (64, 196, 255)
COLORS = [(64, 196, 255), (120, 220, 160), (255, 190, 90),
          (255, 130, 160), (180, 150, 255), (110, 230, 220)]


def font(name: str, size: int):
    from PIL import ImageFont
    path = FONT_DIR / name
    return ImageFont.truetype(str(path), size) if path.exists() \
        else ImageFont.load_default()


def draw_timeline(draw, timings, total, x0=70, y0=170, width=1140):
    small, body = font("DejaVuSans.ttf", 20), font("DejaVuSans.ttf", 22)
    for t in timings:
        y = y0 + t.index * 72
        sx = x0 + width * t.start / total
        ex = x0 + width * t.end / total
        draw.rounded_rectangle([sx, y, max(ex, sx + 8), y + 38], 8,
                               fill=COLORS[t.index % len(COLORS)])
        label = f"S{t.index + 1}  {t.start:.1f}-{t.end:.1f}s  " \
                f"({t.word_count} words)"
        draw.text((x0, y + 42), label, font=small, fill=MUTED)
    axis_y = y0 + len(timings) * 72 + 18
    draw.line([x0, axis_y, x0 + width, axis_y], fill=MUTED, width=2)
    for sec in range(0, int(total) + 1, 10):
        x = x0 + width * sec / total
        draw.line([x, axis_y, x, axis_y + 8], fill=MUTED, width=2)
        draw.text((x - 14, axis_y + 12), f"{sec}s", font=small, fill=MUTED)
    return axis_y + 44


def timeline_png(pkg) -> Path:
    from PIL import Image, ImageDraw
    plan, timings = pkg["plan"], pkg["timings"]
    img = Image.new("RGB", (1280, 720), BG)
    d = ImageDraw.Draw(img)
    d.text((70, 48), "TalkCast AI - sentence timing timeline",
           font=font("DejaVuSans-Bold.ttf", 38), fill=FG)
    d.text((70, 102),
           f"{plan['sentence_count']} sentences | {plan['word_count']} words "
           f"@ {plan['words_per_minute']:g} wpm | estimated "
           f"{plan['estimated_duration_seconds']:.2f}s | "
           f"{plan['viseme_event_count']} viseme-lite events",
           font=font("DejaVuSans.ttf", 23), fill=ACCENT)
    draw_timeline(d, timings, plan["estimated_duration_seconds"])
    p = OUT / "timeline.png"
    img.save(p)
    return p


def cli_png() -> Path:
    from PIL import Image, ImageDraw
    result = subprocess.run(
        [sys.executable, "-m", "talkcast",
         str(ROOT / "examples" / "sample_script.txt"),
         "--portrait", "portrait.jpg", "--out", str(OUT)],
        cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src"),
                       "PATH": "/usr/bin:/bin"},
        capture_output=True, text=True, check=True)
    text = "$ python -m talkcast examples/sample_script.txt " \
           "--portrait portrait.jpg\n" + result.stdout
    lines = []
    for ln in text.splitlines():
        ln = ln.replace(str(ROOT) + "/", "")
        lines.extend(textwrap.wrap(ln, 92, subsequent_indent="  ") or [""])
    img = Image.new("RGB", (1280, 720), (12, 14, 20))
    d = ImageDraw.Draw(img)
    d.text((48, 36), "Real CLI output", font=font("DejaVuSans-Bold.ttf", 32),
           fill=FG)
    y = 100
    for ln in lines:
        d.text((48, y), ln[:96], font=font("DejaVuSansMono.ttf", 21),
               fill=(190, 235, 190))
        y += 30
    p = OUT / "cli_output.png"
    img.save(p)
    return p


def slide(title, body_lines, accent_line=None):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1280, 720), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 10], fill=ACCENT)
    d.text((70, 60), title, font=font("DejaVuSans-Bold.ttf", 42), fill=FG)
    y = 150
    for line in body_lines:
        for wrapped in textwrap.wrap(line, 72) or [""]:
            d.text((70, y), wrapped, font=font("DejaVuSans.ttf", 27),
                   fill=FG)
            y += 40
        y += 14
    if accent_line:
        d.text((70, 640), accent_line, font=font("DejaVuSans-Bold.ttf", 25),
               fill=ACCENT)
    return img


def demo_mp4(pkg) -> Path:
    plan, timings = pkg["plan"], pkg["timings"]
    total = plan["estimated_duration_seconds"]
    frames = [
        slide("TalkCast AI",
              ["Script + portrait photo -> talking-video production package.",
               "Sentence timing, SSML, SRT subtitles, viseme-lite timeline,",
               "and lip-sync backend job manifests."],
              "Pipeline walkthrough - NOT a generated talking video"),
        slide("1. Script in, sentences out",
              [f"{plan['word_count']} words split into "
               f"{plan['sentence_count']} sentences.",
               f"Estimated speaking time: {total:.2f}s at "
               f"{plan['words_per_minute']:g} words per minute,",
               "including punctuation pauses."]),
        slide("2. Subtitles + SSML",
              ["subtitles.srt carries the same timing map.",
               "script.ssml is ready for a real TTS engine -",
               "TalkCast itself does not synthesize voice."],
              "Voice comes from your TTS engine"),
        slide("3. Viseme-lite timeline",
              [f"{plan['viseme_event_count']} mouth-shape events from a",
               "simple grapheme mapping. A planning approximation,",
               "not phoneme recognition and not lip-sync."]),
        slide("4. Backend render jobs",
              ["Manifests prepared for SadTalker, Wav2Lip, MuseTalk.",
               "Run one on a GPU with the portrait + TTS audio",
               "to render the actual talking head."],
              "Face animation comes from the GPU backend"),
    ]
    # Timeline slide uses the real bars.
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1280, 720), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 10], fill=ACCENT)
    d.text((70, 50), "Sentence timing (real output)",
           font=font("DejaVuSans-Bold.ttf", 40), fill=FG)
    draw_timeline(d, timings, total, y0=150)
    frames.insert(2, img)

    out = OUT / "talkcast_demo.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        for i, frame in enumerate(frames):
            frame.save(Path(tmp) / f"frame_{i:02d}.png")
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "1/3",
             "-i", str(Path(tmp) / "frame_%02d.png"),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
             str(out)], check=True, capture_output=True, text=True)
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    script = (ROOT / "examples" / "sample_script.txt").read_text(
        encoding="utf-8")
    pkg = build_package(script, portrait="portrait.jpg")
    for p in write_package(pkg, OUT):
        print(f"wrote {p.relative_to(ROOT)}")
    for p in (timeline_png(pkg), cli_png(), demo_mp4(pkg)):
        print(f"wrote {p.relative_to(ROOT)}")
    plan = pkg["plan"]
    print(f"sentences={plan['sentence_count']} words={plan['word_count']} "
          f"duration={plan['estimated_duration_seconds']:.2f}s "
          f"viseme_events={plan['viseme_event_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
