"""Sentence segmentation and speaking-time estimation.

Model (deliberately simple and documented):
- Speaking time per sentence = word_count * 60 / words_per_minute.
- Internal punctuation adds fixed pauses: comma 0.25s, semicolon/colon
  0.35s, em dash 0.30s.
- A pause follows each sentence: '.' 0.45s, '!'/'?' 0.55s, '...' 0.70s.
This is an estimate for planning/subtitle timing, not a measurement of
any real voice. Real TTS output duration will differ.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "etc",
    "e.g", "i.e", "u.s", "u.k", "approx", "fig", "no",
}
INTERNAL_PAUSES = {",": 0.25, ";": 0.35, ":": 0.35, "—": 0.30}
END_PAUSES = {".": 0.45, "!": 0.55, "?": 0.55, "...": 0.70}
_WORD_RE = re.compile(r"[A-Za-z0-9']+")


@dataclass
class SentenceTiming:
    index: int
    text: str
    start: float
    end: float  # end of speech, before pause_after
    speaking_seconds: float
    internal_pause_seconds: float
    pause_after: float
    word_count: int

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 3)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["duration"] = self.duration
        return d


def words_of(text: str) -> list[str]:
    return _WORD_RE.findall(text)


def segment_sentences(text: str) -> list[str]:
    """Split text into sentences, protecting common abbreviations/decimals."""
    text = " ".join(text.split())
    if not text:
        return []
    # Protect decimals (3.5) and abbreviations (Dr. / e.g.) with a placeholder.
    protected = re.sub(r"(\d)\.(\d)", r"\1<DEC>\2", text)

    def _protect(m: re.Match) -> str:
        token = m.group(0)
        if token.rstrip(".").lower() in ABBREVIATIONS:
            return token.replace(".", "<DOT>")
        return token

    protected = re.sub(r"\b[A-Za-z]+(?:\.[A-Za-z]+)*\.", _protect, protected)
    parts = re.findall(r"[^.!?]+(?:\.\.\.|[.!?]+)?", protected)
    sentences = []
    for part in parts:
        s = part.replace("<DOT>", ".").replace("<DEC>", ".").strip()
        if s and words_of(s):
            sentences.append(s)
    return sentences


def _end_pause(sentence: str) -> float:
    if sentence.endswith("..."):
        return END_PAUSES["..."]
    last = sentence[-1] if sentence else "."
    return END_PAUSES.get(last, 0.45)


def estimate_timings(text: str, wpm: float = 150.0) -> list[SentenceTiming]:
    if wpm <= 0:
        raise ValueError("wpm must be positive")
    timings: list[SentenceTiming] = []
    cursor = 0.0
    for i, sentence in enumerate(segment_sentences(text)):
        wc = len(words_of(sentence))
        speaking = wc * 60.0 / wpm
        internal = sum(
            INTERNAL_PAUSES[ch] for ch in sentence if ch in INTERNAL_PAUSES
        )
        pause_after = _end_pause(sentence)
        end = cursor + speaking + internal
        timings.append(SentenceTiming(
            index=i, text=sentence,
            start=round(cursor, 3), end=round(end, 3),
            speaking_seconds=round(speaking, 3),
            internal_pause_seconds=round(internal, 3),
            pause_after=pause_after, word_count=wc,
        ))
        cursor = end + pause_after
    return timings


def total_duration(timings: list[SentenceTiming]) -> float:
    if not timings:
        return 0.0
    return round(timings[-1].end + timings[-1].pause_after, 3)


def word_timings(timing: SentenceTiming) -> list[dict]:
    """Distribute a sentence's speaking time over words, weighted by length."""
    words = words_of(timing.text)
    if not words:
        return []
    weights = [len(w) + 2 for w in words]
    total_w = sum(weights)
    out, cursor = [], timing.start
    for word, weight in zip(words, weights):
        dur = timing.speaking_seconds * weight / total_w
        out.append({"word": word, "start": round(cursor, 3),
                    "end": round(cursor + dur, 3)})
        cursor += dur
    return out


def srt_timestamp(seconds: float) -> str:
    if seconds < 0:
        raise ValueError("timestamp cannot be negative")
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def to_srt(timings: list[SentenceTiming]) -> str:
    blocks = []
    for i, t in enumerate(timings, start=1):
        blocks.append(
            f"{i}\n{srt_timestamp(t.start)} --> {srt_timestamp(t.end)}\n{t.text}\n"
        )
    return "\n".join(blocks)
