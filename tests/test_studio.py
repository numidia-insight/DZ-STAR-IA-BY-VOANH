import asyncio
import unittest
from unittest.mock import patch
from server import studio

class StudioTests(unittest.TestCase):
    def test_missing_engine(self):
        with patch.dict("os.environ",{"DZ_STAR_WHISPER_EXE":""}):
            with self.assertRaises(RuntimeError):
                studio.configured("DZ_STAR_WHISPER_EXE")
    def test_empty_speech(self):
        with self.assertRaises(ValueError):
            asyncio.run(studio.speak("","output.wav"))
    def test_no_overwrite(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"existing.wav"
            p.write_bytes(b"keep")
            with self.assertRaises(ValueError):
                asyncio.run(studio.speak("bonjour",p))
            self.assertEqual(p.read_bytes(),b"keep")
