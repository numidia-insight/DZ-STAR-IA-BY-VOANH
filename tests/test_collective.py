import asyncio
import unittest
from unittest.mock import patch
from server import collective

class CollectiveTests(unittest.TestCase):
    def test_panel(self):
        calls=[]
        async def fake(messages,**kwargs):
            calls.append((messages[-1]["content"],kwargs["role"]))
            return "answer "+str(len(calls))
        with patch.object(collective.fleet,"PROVIDER","ollama"):
            r=asyncio.run(collective.deliberate("Question",fake))
        self.assertEqual(len(calls),5)
        self.assertNotIn("answer 1",calls[1][0])
        self.assertIn("answer 1",calls[3][0])
        self.assertEqual(r["answer"],"answer 5")
        self.assertFalse(r["verified"])
        self.assertFalse(r["external_actions"])
