import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import job_queue as q

class QueueTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d,patch.object(q,"DB",Path(d)/"jobs.sqlite"):
            low=q.submit("editorial",{},1)
            high=q.submit("fact_check",{},10)
            self.assertEqual(q.claim()["id"],high)
            self.assertIsNone(q.claim())
            self.assertEqual(q.recover_stopped_worker(),1)
            self.assertTrue(q.transition(high,"retry"))
            self.assertEqual(q.claim()["id"],high)
            q.finish(high,{"ok":True})
            self.assertEqual(q.result(high)["result"],{"ok":True})
            self.assertTrue(q.transition(low,"cancel"))
            self.assertIsNone(q.claim())
            with self.assertRaises(ValueError): q.submit("shell",{})
