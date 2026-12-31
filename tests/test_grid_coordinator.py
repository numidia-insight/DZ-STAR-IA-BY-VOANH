import unittest,tempfile
from pathlib import Path
from unittest.mock import patch,AsyncMock
from server import grid_coordinator as g,grid_leases
class CoordinatorTests(unittest.IsolatedAsyncioTestCase):
    async def test_lifecycle(self):
        job={"id":"a"*32,"kind":"text","model":"m","digest":"d","prompt":"Bonjour","max_tokens":32}
        inv={"models":[{"name":"m","digest":"d","embedding":False}]}
        resources={"ram":{"available":16*1024**3},"gpu":{"status":"not_configured"}}
        result={"id":job["id"],"model":"m","digest":"d","text":"Bonjour","verified":False}
        with tempfile.TemporaryDirectory() as d,patch.object(grid_leases,"DB",Path(d)/"grid.sqlite"),patch.object(g.fleet,"PROVIDER","ollama"),patch.object(g.fleet,"LOCAL_MODELS",{"general":"m"}),patch.object(g.model_manager,"inventory",AsyncMock(return_value=inv)),patch.object(g.monitor,"snapshot",return_value=resources),patch.object(g.grid_worker,"execute",AsyncMock(return_value=result)) as worker:
            self.assertEqual((await g.run(job,4))["state"],"completed")
            self.assertEqual((await g.run(job,4))["state"],"reserved_or_interrupted")
            self.assertEqual(worker.await_count,1)
            self.assertEqual(grid_leases.result(job['id']),result)
            self.assertTrue(grid_leases.history()[0]['has_result'])
