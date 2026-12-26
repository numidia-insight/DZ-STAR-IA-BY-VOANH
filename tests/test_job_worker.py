import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,AsyncMock
from server import job_worker as w,job_queue as q

class WorkerTests(unittest.TestCase):
    def test_worker(self):
        with tempfile.TemporaryDirectory() as d,patch.object(q,"DB",Path(d)/"jobs.sqlite"),patch.object(w.fleet,"PROVIDER","ollama"),patch.object(w.performance,"report",return_value={"admission":{"recommendation":"defer_new_heavy_job"}}) as report,patch.object(w.fact_check,"assess",new_callable=AsyncMock) as assess:
            ident=q.submit("fact_check",{"claim":"Example"})
            self.assertEqual(asyncio.run(w.run_one())["state"],"deferred")
            assess.assert_not_called()
            report.return_value={"admission":{"recommendation":"normal"}}
            assess.return_value={"verified":False}
            self.assertEqual(asyncio.run(w.run_one())["state"],"completed")
            self.assertEqual(q.result(ident)["result"],{"verified":False})
