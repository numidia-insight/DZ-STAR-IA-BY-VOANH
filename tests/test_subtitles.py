import unittest
from server.subtitles import parse_srt,render

class SubtitleTests(unittest.TestCase):
    def test_roundtrip(self):
        cues=parse_srt("1\n00:00:01,200 --> 00:00:03,000\nBonjour <test>\n\n2\n00:00:03,000 --> 00:00:04,000\nمرحبا")
        self.assertEqual(cues[0]["start_ms"],1200)
        self.assertIn("00:00:01.200 --> 00:00:03.000",render(cues,"vtt"))
        self.assertIn("&lt;test&gt;",render(cues,"vtt"))
        with self.assertRaises(ValueError): parse_srt("1\n00:00:03,000 --> 00:00:01,000\nInvalid")
