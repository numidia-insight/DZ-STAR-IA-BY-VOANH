import unittest,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
from server import node_registry as n
class TrustTests(unittest.TestCase):
    def test_enrollment(self):
        with tempfile.TemporaryDirectory() as d,patch.object(n,"DB",Path(d)/"nodes.sqlite"):
            n.register("PC","192.168.1.2","compute")
            n.register("NAS","192.168.1.3","storage")
            key=b"x"*32
            fp=hashlib.sha256(key).hexdigest()
            with self.assertRaises(ValueError): n.enroll("PC",key.hex(),"0"*64)
            with self.assertRaises(ValueError): n.enroll("NAS",key.hex(),fp)
            n.enroll("PC",key.hex(),fp)
            with self.assertRaises(ValueError): n.enroll("PC",key.hex(),fp)
            self.assertTrue(n.revoke("PC"))
            n.enroll("PC",key.hex(),fp)
            n.remove("PC")
            n.register("PC","192.168.1.2","compute")
            self.assertTrue(all(x["fingerprint"] is None for x in n.inventory()))
