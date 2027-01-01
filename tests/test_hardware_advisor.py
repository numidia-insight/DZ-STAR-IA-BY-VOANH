import unittest
from server.hardware_advisor import assess,GIB

class HardwareTests(unittest.TestCase):
    def test_advice(self):
        r={"ram":{"available":16*GIB},"disk":{"free":100*10**9},"gpu":{"status":"not_configured","devices":[]}}
        self.assertEqual(assess(r)["models"][0]["state"],"cpu_candidate")
        self.assertIsNone(assess(r)["free_vram_gib"])
        r["gpu"]={"status":"ok","devices":[{"free_mib":12000}]}
        self.assertEqual(assess(r)["models"][0]["state"],"gpu_candidate")
        r["disk"]["free"]=1
        self.assertEqual(assess(r)["models"][0]["state"],"disk_low")
