import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import inference_gate as g

class GateTests(unittest.TestCase):
    def test_gate(self):
        async def run():
            async with g.gate():
                with self.assertRaises(TimeoutError):
                    async with g.gate(timeout=0): pass
            async with g.gate(timeout=0): pass
        with tempfile.TemporaryDirectory() as d, patch.object(g,"ROOT",Path(d)):
            asyncio.run(run())
    def test_metrics(self):
        g.record("model",{"eval_count":20,"eval_duration":2000000000},0.1)
        self.assertEqual(g.metrics()[-1]["tokens_per_second"],10)
