"""TalkCast AI CLI: script + portrait reference -> production package."""
from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

from .backends import backend_jobs
from .ssml import to_ssml
from .timing import estimate_timings, to_srt, total_duration, words_of
from .visemes import VISEME_LEGEND, viseme_timeline


def build_package(script: str, portrait: str = "portrait.jpg",
                  wpm: float = 150.0, voice: str | None = None) -> dict:
    timings = estimate_timings(script, wpm=wpm)
    if not timings:
        raise ValueError("script contains no sentences")
    events = viseme_timeline(timings)
    plan = {
        "tool": "TalkCast AI",
        "honesty_note": "TalkCast prepares timing, SSML, subtitles, a "
                        "viseme-lite approximation and backend job "
                        "manifests. It does NOT synthesize voice or "
                        "animate a face; a TTS engine and a lip-sync "
                        "GPU backend do that.",
        "portrait_reference": portrait,
        "words_per_minute": wpm,
        "word_count": len(words_of(script)),
        "sentence_count": len(timings),
        "estimated_duration_seconds": total_duration(timings),
        "viseme_event_count": len(events),
        "sentences": [t.to_dict() for t in timings],
    }
    return {"plan": plan, "timings": timings, "events": events,
            "ssml": to_ssml(timings, voice=voice),
            "srt": to_srt(timings),
            "jobs": backend_jobs(portrait)}


def write_package(pkg: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []

    def _write(name: str, content: str) -> None:
        p = out_dir / name
        p.write_text(content, encoding="utf-8")
        written.append(p)

    _write("production_plan.json",
           json.dumps(pkg["plan"], indent=2) + "\n")
    _write("script.ssml", pkg["ssml"])
    _write("subtitles.srt", pkg["srt"])
    _write("viseme_timeline.json", json.dumps(
        {"approximation": "grapheme-to-viseme mapping, not phoneme "
                          "recognition", "legend": VISEME_LEGEND,
         "events": pkg["events"]}, indent=2) + "\n")
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf, fieldnames=["start", "end", "viseme", "word", "sentence_index"])
    writer.writeheader()
    writer.writerows(pkg["events"])
    _write("viseme_timeline.csv", buf.getvalue())
    _write("backend_jobs.json", json.dumps(pkg["jobs"], indent=2) + "\n")
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="talkcast",
        description="Script + portrait reference -> talking-video "
                    "production package (timing, SSML, SRT, viseme-lite "
                    "timeline, lip-sync backend manifests).")
    parser.add_argument("script", nargs="?", help="path to script .txt")
    parser.add_argument("--text", help="script text instead of a file")
    parser.add_argument("--portrait", default="portrait.jpg",
                        help="portrait photo reference for backend jobs")
    parser.add_argument("--wpm", type=float, default=150.0,
                        help="speaking rate, words per minute (default 150)")
    parser.add_argument("--voice", help="optional TTS voice name for SSML")
    parser.add_argument("--out", default="outputs", help="output directory")
    args = parser.parse_args(argv)

    if args.text:
        script = args.text
    elif args.script:
        script = Path(args.script).read_text(encoding="utf-8")
    else:
        parser.error("provide a script file or --text")
    pkg = build_package(script, portrait=args.portrait, wpm=args.wpm,
                        voice=args.voice)
    written = write_package(pkg, Path(args.out))
    plan = pkg["plan"]
    print("TalkCast AI - production package ready")
    print(f"  sentences        : {plan['sentence_count']}")
    print(f"  words            : {plan['word_count']} @ {args.wpm:g} wpm")
    print(f"  est. duration    : {plan['estimated_duration_seconds']:.2f}s")
    print(f"  viseme events    : {plan['viseme_event_count']} "
          "(grapheme approximation)")
    print(f"  backend manifests: {len(pkg['jobs'])} "
          "(SadTalker, Wav2Lip, MuseTalk - not executed)")
    for p in written:
        print(f"  wrote {p}")
    print("Next: feed script.ssml to a TTS engine, then run a backend "
          "job with the portrait + generated audio on a GPU.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
