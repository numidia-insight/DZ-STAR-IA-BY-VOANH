import asyncio
import json
import unittest
from unittest.mock import AsyncMock,patch
from server import fusion

class FusionTests(unittest.TestCase):
    def test_scoped_evidence(self):
        search=AsyncMock(return_value=[{"titre":"local","texte":"document evidence"}])
        call=AsyncMock(return_value=json.dumps({"answer":"analysis","references":[1]}))
        with patch.object(fusion.fleet,"PROVIDER","ollama"),patch.object(fusion.knowledge,"database"),patch.object(fusion.knowledge_graph,"search",return_value=[]) as graph,patch.object(fusion.learning,"relevant",return_value=[]) as learn:
            result=asyncio.run(fusion.answer("energy","private",search,call))
            self.assertEqual(result["workspace"],"private")
            self.assertFalse(result["verified"])
            graph.assert_called_once_with("private","energy",accepted_only=True)
            learn.assert_called_once_with("private","energy")
            call.return_value=json.dumps({"answer":"analysis","references":[99]})
            with self.assertRaises(ValueError): asyncio.run(fusion.answer("energy","private",search,call))
