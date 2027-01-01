import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import model_registry as m

class RegistryTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d, patch.object(m,"ROOT",Path(d)/"db"):
            p=Path(d)/"candidate.gguf"
            p.write_bytes(b"fixture")
            i=m.register("candidate-v1","base",p,"a"*64)
            self.assertEqual(m.inventory()[0]["status"],"candidate")
            p.write_bytes(b"changed")
            with self.assertRaises(ValueError): m.review(i,"qualified","manual review")
            p.write_bytes(b"fixture")
            m.review(i,"qualified","manual review")
            self.assertEqual(m.inventory()[0]["status"],"qualified")
            m.review(i,"revoked","regression")
            self.assertEqual(m.inventory()[0]["status"],"revoked")
