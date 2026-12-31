import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from server import node_registry as n
class NodeTests(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as d,patch.object(n,"DB",Path(d)/"nodes.sqlite"):
            n.register("NAS","192.168.1.20","storage")
            self.assertEqual(n.inventory()[0]["status"],"unverified")
            for address in ("8.8.8.8","127.0.0.1","169.254.1.1","192.168.1.20"):
                with self.assertRaises(ValueError): n.register("Other",address,"compute")
            self.assertTrue(n.remove("NAS"))
            self.assertEqual(n.inventory(),[])
