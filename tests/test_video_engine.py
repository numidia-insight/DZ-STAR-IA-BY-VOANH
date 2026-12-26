import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,AsyncMock
from server import video_engine as v

class VideoTests(unittest.TestCase):
    def test_conversion(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"input.mp4";src.write_bytes(b"fixture")
            dest=Path(d)/"audio.wav"
            async def fake(exe,args,**kw):
                self.assertIn("file,pipe",args)
                self.assertIn("-nostdin",args)
                Path(args[-1]).write_bytes(b"mock audio")
            with patch.object(v,"configured",return_value="ffmpeg"),patch.object(v,"run",side_effect=fake):
                asyncio.run(v.convert(src,dest))
                self.assertEqual(dest.read_bytes(),b"mock audio")
                with self.assertRaises(ValueError): asyncio.run(v.convert(src,dest))
                with self.assertRaises(ValueError): asyncio.run(v.convert(src,Path(d)/"bad.exe"))
