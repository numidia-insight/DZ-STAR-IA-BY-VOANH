import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import knowledge

class KnowledgeWorkspaceTests(unittest.TestCase):
    def test_isolation(self):
        async def embed(texts): return [[1.,0.] for _ in texts]
        with tempfile.TemporaryDirectory() as d, patch.object(knowledge,"ROOT",Path(d)/"index"), patch.object(knowledge,"embed",embed):
            p=Path(d)/"private.txt";p.write_text("secret alpha",encoding="utf-8")
            asyncio.run(knowledge.ingest(p,"private"))
            self.assertEqual(knowledge.sources(),[])
            self.assertEqual(asyncio.run(knowledge.search("secret",workspace="media")),[])
            self.assertEqual(len(asyncio.run(knowledge.search("secret",workspace="private"))),1)
            source=knowledge.sources("private")[0][0]
            self.assertEqual(knowledge.remove(source,"media"),0)
            self.assertEqual(knowledge.remove(source,"private"),1)
            with self.assertRaises(ValueError): knowledge.database("../private")
            self.assertNotEqual(knowledge.database("A"),knowledge.database("a"))
