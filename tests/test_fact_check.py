import asyncio
import json
import unittest
from unittest.mock import AsyncMock,patch
from server import fact_check

class FactCheckTests(unittest.TestCase):
    def test_evidence(self):
        search=AsyncMock(return_value=[{"titre":"A","texte":"The report states ten units."}])
        call=AsyncMock(return_value=json.dumps({"observations":[{"id":1,"quote":"The report states ten units.","relation":"supports","explanation":"Reported count"},{"id":1,"quote":"Invented quotation","relation":"contradicts","explanation":"Invalid"}]}))
        with patch.object(fact_check.fleet,"PROVIDER","ollama"):
            r=asyncio.run(fact_check.assess("Ten units",search=search,call=call))
            self.assertEqual(r["assessment"],"supported_by_excerpts")
            self.assertEqual(len(r["observations"]),1)
            self.assertFalse(r["verified"])
            search.return_value=[]
            self.assertEqual(asyncio.run(fact_check.assess("Ten units",search=search,call=call))["assessment"],"insufficient")
