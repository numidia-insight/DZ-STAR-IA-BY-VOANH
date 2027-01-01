import asyncio
import json
import unittest
from unittest.mock import patch,AsyncMock
from server import editorial

class EditorialTests(unittest.TestCase):
    def test_references(self):
        srt="1\n00:00:01,000 --> 00:00:02,000\nBonjour"
        call=AsyncMock(return_value=json.dumps({"title":"Test","sections":[{"text":"Greeting","references":[1]}]}))
        with patch.object(editorial.fleet,"PROVIDER","ollama"):
            r=asyncio.run(editorial.draft(srt,call=call))
            self.assertEqual(r["sections"][0]["references"][0]["start_ms"],1000)
            self.assertFalse(r["published"])
            call.return_value=json.dumps({"title":"Test","sections":[{"text":"Fake","references":[2]}]})
            with self.assertRaises(ValueError): asyncio.run(editorial.draft(srt,call=call))
