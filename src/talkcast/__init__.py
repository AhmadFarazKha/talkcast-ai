"""TalkCast AI: talking-video production package builder.

Prepares sentence timing, SSML, SRT subtitles, a viseme-lite mouth-shape
approximation, and lip-sync backend job manifests. Voice synthesis and
face animation are done by external TTS / GPU backends, not by this tool.
"""
from .backends import BACKENDS, backend_jobs
from .ssml import to_ssml
from .timing import estimate_timings, segment_sentences, to_srt, total_duration
from .visemes import VISEME_LEGEND, viseme_timeline, word_visemes

__version__ = "0.1.0"
__all__ = [
    "BACKENDS", "VISEME_LEGEND", "backend_jobs", "estimate_timings",
    "segment_sentences", "to_srt", "to_ssml", "total_duration",
    "viseme_timeline", "word_visemes", "__version__",
]
