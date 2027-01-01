import unittest
from server.performance import summarize,admission

class PerformanceTests(unittest.TestCase):
    def test_summary(self):
        rows=[{"model":"a","tokens_per_second":10,"wait_seconds":1},{"model":"a","tokens_per_second":20,"wait_seconds":5},{"model":"a","tokens_per_second":float("nan"),"wait_seconds":2}]
        r=summarize(rows)[0]
        self.assertEqual(r["median_tokens_per_second"],15)
        self.assertEqual(r["p95_wait_seconds"],5)
        self.assertEqual(r["samples"],3)
    def test_admission(self):
        self.assertEqual(admission(1024**3,16*1024**3,10)["recommendation"],"defer_new_heavy_job")
        self.assertEqual(admission(8*1024**3,16*1024**3,20)["recommendation"],"normal")
        self.assertTrue(admission(8*1024**3,16*1024**3,95)["advisory_only"])
