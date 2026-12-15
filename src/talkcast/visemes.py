"""Viseme-lite mouth-shape timeline: a grapheme approximation.

IMPORTANT: this is NOT phoneme recognition and NOT lip-sync. Letters are
mapped to coarse mouth-shape categories with simple rules (digraphs first).
Real lip-sync backends (SadTalker / Wav2Lip / MuseTalk) derive mouth motion
from the actual audio waveform; this timeline is a planning/preview aid,
useful for storyboarding, rough 2D rigs, and sanity-checking timing.
"""
from __future__ import annotations

from .timing import SentenceTiming, word_timings

VISEME_LEGEND = {
    "REST": "mouth closed / silence",
    "MBP_closed": "lips pressed together (m, b, p)",
    "FV_labiodental": "upper teeth on lower lip (f, v)",
    "TH_dental": "tongue between teeth (th)",
    "SH_rounded": "lips pushed forward (sh, ch, j)",
    "W_rounded": "tight lip rounding (w, oo)",
    "O_round": "rounded open mouth (o)",
    "U_round": "small rounded mouth (u)",
    "A_open": "jaw open (a)",
    "E_wide": "mouth stretched wide (e)",
    "I_wide": "slight smile, teeth close (i, y)",
    "TDN_alveolar": "tongue tip up (t, d, n, l)",
    "SZ_teeth": "teeth close, hiss (s, z, c, x)",
    "KG_back": "back of tongue raised (k, g, q)",
    "R_curled": "tongue curled back (r)",
    "H_open": "relaxed open breath (h)",
}

_DIGRAPHS = {"th": "TH_dental", "sh": "SH_rounded", "ch": "SH_rounded",
             "oo": "W_rounded", "ph": "FV_labiodental", "wh": "W_rounded"}
_LETTERS = {
    **dict.fromkeys("mbp", "MBP_closed"),
    **dict.fromkeys("fv", "FV_labiodental"),
    **dict.fromkeys("wj", "W_rounded"),
    "j": "SH_rounded",
    "a": "A_open", "e": "E_wide", "i": "I_wide", "y": "I_wide",
    "o": "O_round", "u": "U_round",
    **dict.fromkeys("tdnl", "TDN_alveolar"),
    **dict.fromkeys("szcx", "SZ_teeth"),
    **dict.fromkeys("kgq", "KG_back"),
    "r": "R_curled", "h": "H_open",
}


def word_visemes(word: str) -> list[str]:
    """Map one word's letters to viseme categories (approximation)."""
    w = "".join(c for c in word.lower() if c.isalpha())
    out, i = [], 0
    while i < len(w):
        pair = w[i:i + 2]
        if pair in _DIGRAPHS:
            out.append(_DIGRAPHS[pair])
            i += 2
        elif w[i] in _LETTERS:
            out.append(_LETTERS[w[i]])
            i += 1
        else:
            i += 1
    # Collapse repeats within the word (e.g. "hello" ll -> one event).
    collapsed = []
    for v in out:
        if not collapsed or collapsed[-1] != v:
            collapsed.append(v)
    return collapsed


def viseme_timeline(timings: list[SentenceTiming]) -> list[dict]:
    """Timed viseme events across all sentences, REST during pauses."""
    events: list[dict] = []
    for t in timings:
        for wt in word_timings(t):
            shapes = word_visemes(wt["word"]) or ["REST"]
            step = (wt["end"] - wt["start"]) / len(shapes)
            for k, shape in enumerate(shapes):
                events.append({
                    "start": round(wt["start"] + k * step, 3),
                    "end": round(wt["start"] + (k + 1) * step, 3),
                    "viseme": shape, "word": wt["word"],
                    "sentence_index": t.index,
                })
        events.append({
            "start": t.end, "end": round(t.end + t.pause_after, 3),
            "viseme": "REST", "word": "", "sentence_index": t.index,
        })
    # Merge adjacent identical shapes (keeps first word label).
    merged: list[dict] = []
    for e in events:
        if merged and merged[-1]["viseme"] == e["viseme"] \
                and abs(merged[-1]["end"] - e["start"]) < 0.002:
            merged[-1]["end"] = e["end"]
        else:
            merged.append(dict(e))
    return merged
