import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from talkcast.backends import backend_jobs
from talkcast.cli import build_package
from talkcast.ssml import to_ssml
from talkcast.timing import (estimate_timings, segment_sentences,
                             srt_timestamp, to_srt, total_duration)
from talkcast.visemes import viseme_timeline, word_visemes


class TestSegmentation(unittest.TestCase):
    def test_basic_split(self):
        self.assertEqual(
            segment_sentences("Hello world. How are you? Great!"),
            ["Hello world.", "How are you?", "Great!"])

    def test_abbreviation_and_decimal_protected(self):
        s = segment_sentences("Dr. Khan scored 3.5 points. Well done.")
        self.assertEqual(len(s), 2)
        self.assertIn("Dr. Khan", s[0])
        self.assertIn("3.5", s[0])

    def test_empty(self):
        self.assertEqual(segment_sentences("   "), [])


class TestTiming(unittest.TestCase):
    def test_duration_maths(self):
        # 10 words at 150 wpm = 4.0s speaking + 0.45s end pause.
        t = estimate_timings("One two three four five six seven eight "
                             "nine ten.", wpm=150)
        self.assertEqual(len(t), 1)
        self.assertAlmostEqual(t[0].speaking_seconds, 4.0)
        self.assertAlmostEqual(total_duration(t), 4.45)

    def test_comma_pause_and_contiguity(self):
        t = estimate_timings("Hello, world. Next line here.", wpm=150)
        self.assertAlmostEqual(t[0].internal_pause_seconds, 0.25)
        # Second sentence starts exactly after first end + pause.
        self.assertAlmostEqual(t[1].start, t[0].end + t[0].pause_after,
                               places=3)

    def test_bad_wpm(self):
        with self.assertRaises(ValueError):
            estimate_timings("Hi.", wpm=0)


class TestOutputs(unittest.TestCase):
    def test_srt_timestamp(self):
        self.assertEqual(srt_timestamp(0), "00:00:00,000")
        self.assertEqual(srt_timestamp(65.25), "00:01:05,250")
        self.assertEqual(srt_timestamp(3661.5), "01:01:01,500")

    def test_srt_blocks(self):
        srt = to_srt(estimate_timings("Hello world. Bye now."))
        self.assertIn("1\n00:00:00,000 -->", srt)
        self.assertIn("Hello world.", srt)
        self.assertIn("2\n", srt)

    def test_ssml_escaping(self):
        ssml = to_ssml(estimate_timings("Fish & chips <tasty>."),
                       voice='Test "Voice"')
        self.assertIn("Fish &amp; chips &lt;tasty&gt;.", ssml)
        self.assertIn("&quot;", ssml)
        self.assertIn("<break", ssml)


class TestVisemes(unittest.TestCase):
    def test_mapping(self):
        self.assertEqual(word_visemes("mama")[0], "MBP_closed")
        self.assertEqual(word_visemes("the")[0], "TH_dental")
        self.assertIn("FV_labiodental", word_visemes("five"))
        self.assertIn("W_rounded", word_visemes("moon"))

    def test_timeline_monotonic_with_rest(self):
        events = viseme_timeline(estimate_timings("Hello world. Bye."))
        self.assertTrue(events)
        for a, b in zip(events, events[1:]):
            self.assertLessEqual(a["start"], b["start"] + 1e-9)
            self.assertAlmostEqual(a["end"], b["start"], places=2)
        self.assertTrue(any(e["viseme"] == "REST" for e in events))


class TestBackendsAndPackage(unittest.TestCase):
    def test_backend_manifests_honest(self):
        jobs = backend_jobs("me.jpg")
        self.assertEqual([j["backend"] for j in jobs],
                         ["sadtalker", "wav2lip", "musetalk"])
        for j in jobs:
            self.assertIn("not executed", j["status"])
            self.assertIn("me.jpg", j["command"] + j["portrait_reference"])

    def test_build_package(self):
        pkg = build_package("Hello world. This is TalkCast.",
                            portrait="p.jpg")
        self.assertEqual(pkg["plan"]["sentence_count"], 2)
        self.assertGreater(pkg["plan"]["estimated_duration_seconds"], 0)
        self.assertIn("does NOT synthesize", pkg["plan"]["honesty_note"])


if __name__ == "__main__":
    unittest.main()
