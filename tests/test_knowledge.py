import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock
from server import knowledge

class KnowledgeTests(unittest.TestCase):
    def test_roundtrip(self):
        async def run():
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"doc.txt"
                p.write_text("Archive historique", encoding="utf-8")
                with patch.object(knowledge,"ROOT",Path(d)/"index"), patch.object(knowledge,"embed",new=AsyncMock(return_value=[[1.0,0.0]])):
                    self.assertEqual(await knowledge.ingest(p),1)
                    result=await knowledge.search("histoire")
                    self.assertEqual(result[0]["texte"],"Archive historique")
        asyncio.run(run())
    def test_cosine(self):
        self.assertAlmostEqual(knowledge.cosine([1,0],[1,0]),1)
        self.assertEqual(knowledge.cosine([1],[1,2]),-1)
