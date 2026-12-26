import asyncio
import tempfile
import unittest
from pathlib import Path
from server import studio, local_images

class VisualTests(unittest.TestCase):
    def test_dimensions(self):
        with self.assertRaises(ValueError):
            asyncio.run(local_images.generate("test","output.png",4096,4096))
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"image.png"
            p.write_bytes(b"keep")
            with self.assertRaises(ValueError):
                asyncio.run(local_images.generate("test",p))
            self.assertEqual(p.read_bytes(),b"keep")
    def test_ocr_extension(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"file.exe"
            p.touch()
            with self.assertRaises(ValueError):
                asyncio.run(studio.ocr(p))
