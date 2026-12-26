import asyncio
import json
import unittest
from unittest.mock import patch
from server import deep_research as r

class ResearchTests(unittest.TestCase):
    def test_references(self):
        async def search(q,limit): return [{"titre":"doc","texte":"evidence"}]
        async def call(*args,**kwargs):
            return json.dumps({"findings":[{"claim":"valid id","references":[1]},{"claim":"invented","references":[99]},{"claim":"boolean","references":[True]}],"gaps":[]})
        with patch.object(r.fleet,"PROVIDER","ollama"):
            result=asyncio.run(r.research("question",search,call))
        self.assertEqual(len(result["findings"]),1)
        self.assertFalse(result["findings"][0]["verified"])
    def test_empty(self):
        async def search(q,limit): return []
        with patch.object(r.fleet,"PROVIDER","ollama"):
            self.assertEqual(asyncio.run(r.research("question",search))["status"],"no_evidence")
