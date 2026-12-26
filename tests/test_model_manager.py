import unittest
from server.model_manager import summarize

class ModelManagerTests(unittest.TestCase):
    def test_inventory(self):
        r=summarize([{"name":"a:8b","size":100,"digest":"example","details":{"quantization_level":"Q4"}}],[{"name":"a:8b","size_vram":80}],{"general":"a:8b","coding":"b:32b"})
        self.assertEqual(r["missing_roles"],["coding"])
        self.assertEqual(r["models"][0]["roles"],["general"])
        self.assertEqual(r["running"][0]["vram_bytes"],80)
        self.assertFalse(r["digest_verified"])
