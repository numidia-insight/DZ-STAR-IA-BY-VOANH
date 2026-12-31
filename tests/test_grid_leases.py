import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from server import grid_leases as g
class LeaseTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d,patch.object(g,"DB",Path(d)/"leases.sqlite"),patch.object(g.time,"time",return_value=100) as clock:
            job="a"*32
            token=g.reserve(job,"PC",30)
            self.assertTrue(token)
            self.assertIsNone(g.reserve(job,"GPU"))
            self.assertIsNone(g.reserve("b"*32,"PC"))
            clock.return_value=131
            self.assertIsNone(g.reserve("b"*32,"PC"))
            self.assertFalse(g.finish(job,"PC",token))
            self.assertIsNone(g.reserve(job,"GPU"))
            with self.assertRaises(ValueError): g.recover(job)
            self.assertTrue(g.recover(job,True))
            new=g.reserve(job,"GPU")
            self.assertNotEqual(token,new)
            self.assertFalse(g.finish(job,"GPU",token))
            self.assertTrue(g.finish(job,"GPU",new))
            self.assertIsNone(g.reserve(job,"PC"))
