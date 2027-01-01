import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock,patch
from server import knowledge

class DocumentIngestionTests(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d,patch.object(knowledge,"ROOT",Path(d)),patch.object(knowledge,"embed",AsyncMock(return_value=[[1.0,0.0]])):
            self.assertEqual(asyncio.run(knowledge.ingest_bytes("test.txt",b"Local evidence","private")),1)
            self.assertEqual(len(knowledge.sources("private")),1)
            self.assertEqual(knowledge.sources("other"),[])
            with self.assertRaises(ValueError): asyncio.run(knowledge.ingest_bytes("../test.txt",b"test","private"))
            with self.assertRaises(ValueError): asyncio.run(knowledge.ingest_bytes("empty.txt",b"","private"))
    def test_failed_batch(self):
        with tempfile.TemporaryDirectory() as d,patch.object(knowledge,"ROOT",Path(d)),patch.object(knowledge,"embed",AsyncMock(side_effect=[[[1.0]]*16,RuntimeError("offline")])):
            with self.assertRaises(RuntimeError): asyncio.run(knowledge.ingest_bytes("long.txt",b"x"*25000,"private"))
            self.assertEqual(knowledge.sources("private"),[])
