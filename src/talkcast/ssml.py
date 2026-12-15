"""SSML generation for TTS engines (Azure / Google / Amazon Polly style).

TalkCast does not synthesize speech. This module only emits standards-
shaped SSML that a real TTS engine can consume.
"""
from __future__ import annotations

from xml.sax.saxutils import escape

from .timing import SentenceTiming


def to_ssml(timings: list[SentenceTiming], voice: str | None = None,
            rate_percent: int = 100, lang: str = "en-US") -> str:
    if not 25 <= rate_percent <= 300:
        raise ValueError("rate_percent must be between 25 and 300")
    lines = [
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        f'xml:lang="{escape(lang, {chr(34): "&quot;"})}">'
    ]
    indent = "  "
    if voice:
        lines.append(f'  <voice name="{escape(voice, {chr(34): "&quot;"})}">')
        indent = "    "
    lines.append(f'{indent}<prosody rate="{rate_percent}%">')
    for t in timings:
        lines.append(f"{indent}  <s>{escape(t.text)}</s>")
        lines.append(
            f'{indent}  <break time="{int(round(t.pause_after * 1000))}ms"/>'
        )
    lines.append(f"{indent}</prosody>")
    if voice:
        lines.append("  </voice>")
    lines.append("</speak>")
    return "\n".join(lines) + "\n"
