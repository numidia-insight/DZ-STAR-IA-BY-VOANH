import asyncio
import json
import unittest
from unittest.mock import AsyncMock,patch
from server import semantic_engine as s

class SemanticTests(unittest.TestCase):
    def test_evidence(self):
        quote="Paris is the capital of France."
        valid={"subject":"Paris","predicate":"capital of","object":"France","evidence_id":1,"quote":quote}
        search=AsyncMock(return_value=[{"titre":"document","texte":quote,"chunk_id":"abc"}])
        call=AsyncMock(return_value=json.dumps({"relations":[valid,dict(valid,quote="Fabricated quotation"),dict(valid,evidence_id=99),valid]}))
        with patch.object(s.fleet,"PROVIDER","ollama"),patch.object(s.knowledge,"database"),patch.object(s.knowledge_graph,"propose",return_value=7) as propose:
            r=asyncio.run(s.extract("capital","default",search,call))
            self.assertEqual(len(r["proposals"]),1)
            self.assertFalse(r["auto_accepted"])
            propose.assert_called_once_with("default","Paris","capital of","France","document [chunk abc]",quote)
