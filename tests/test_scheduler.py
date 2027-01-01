import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import scheduler

class SchedulerTests(unittest.TestCase):
    def test_schedule(self):
        with tempfile.TemporaryDirectory() as d, patch.object(scheduler,"ROOT",Path(d)):
            mid=scheduler.add("report","daily",now=0)
            self.assertIsNone(scheduler.claim(86399))
            self.assertEqual(scheduler.claim(86400)[0],mid)
            self.assertIsNone(scheduler.claim(172800))
            scheduler.recover()
            self.assertEqual(scheduler.claim(172800)[0],mid)
            scheduler.recover()
            scheduler.disable(mid)
            self.assertIsNone(scheduler.claim(999999))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            scheduler.add("","daily")
