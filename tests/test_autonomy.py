import asyncio
import json
import unittest
from unittest.mock import patch
from server import autonomy

class AutonomyTests(unittest.TestCase):
    def test_invalid_role(self):
        with self.assertRaises(ValueError):
            autonomy.validate_plan(json.dumps({"steps":[{"role":"shell","task":"test"}]}))
    def test_step_limit(self):
        with self.assertRaises(ValueError):
            autonomy.validate_plan(json.dumps({"steps":[{"role":"writing","task":"test"}]*7}))
    def test_mission(self):
        calls=[]
        async def fake(messages,**kw):
            calls.append(kw["role"])
            if len(calls)==1:
                return '{"steps":[{"role":"coding","task":"proposal"}]}'
            return "text"
        with patch.object(autonomy.fleet,"PROVIDER","ollama"):
            result=asyncio.run(autonomy.execute("test",fake))
        self.assertEqual(calls,["reasoning","coding","review","writing"])
        self.assertFalse(result["external_actions"])
