import unittest
from unittest.mock import patch
from server import model_store as s

class StoreTests(unittest.TestCase):
    def test_consent(self):
        with patch.object(s.fleet,"PROVIDER","ollama"),patch.dict(s.os.environ,{"DZ_STAR_ALLOW_MODEL_DOWNLOAD":"1"}):
            with self.assertRaises(PermissionError): s.validate("qwen3:4b")
            with self.assertRaises(ValueError): s.validate("unknown",True)
        with patch.object(s.fleet,"PROVIDER","ollama"),patch.dict(s.os.environ,{"DZ_STAR_ALLOW_MODEL_DOWNLOAD":"0"}):
            with self.assertRaises(PermissionError): s.validate("qwen3:4b",True)
    def test_cloud_disabled(self):
        with patch.object(s.fleet,"PROVIDER","agnes"):
            self.assertFalse(s.enabled())
