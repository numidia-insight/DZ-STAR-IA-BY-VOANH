import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import autonomy, mission_store, monitor

class PersistenceTests(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d, patch.object(mission_store,"ROOT",Path(d)), patch.object(autonomy.fleet,"PROVIDER","ollama"):
            state=mission_store.create("goal")
            state["plan"]=[{"role":"coding","task":"first"},{"role":"writing","task":"second"}]
            state["results"]=[{"role":"coding","task":"first","answer":"saved"}]
            mission_store.save(state)
            calls=[]
            async def fake(messages,**kw):
                calls.append(kw["role"])
                return "result"
            result=asyncio.run(autonomy.execute("goal",fake,mission_store.load(state["id"])))
            self.assertEqual(calls,["writing","review","writing"])
            self.assertEqual(result["steps"][0]["answer"],"saved")
            self.assertEqual(mission_store.load(state["id"])["status"],"completed")
    def test_path(self):
        with self.assertRaises(ValueError):
            mission_store.path_for("../private")
    def test_monitor(self):
        data=monitor.snapshot()
        self.assertGreater(data["ram"]["total"],0)
        self.assertGreater(data["disk"]["total"],0)
