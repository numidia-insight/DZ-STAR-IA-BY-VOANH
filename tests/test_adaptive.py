import unittest
from server.adaptive import recommend
from server.model_compare import GROUPS

class AdaptiveTests(unittest.TestCase):
    def test_ranking(self):
        def model(name,passed,seconds):
            return {"model":name,"digest":name+"hash","cases":[{"case":c,"passed":i<passed,"seconds":seconds} for i,c in enumerate(c for c,g in GROUPS.items() if g=="reasoning")]}
        report={"results":[model("accurate",5,3),model("fast",4,1),model("weak",3,0.1),model("stale",5,0.1)]}
        installed={n:n+"hash" for n in ("accurate","fast","weak")}
        self.assertEqual(recommend(report,installed,"reasoning")["recommended"]["model"],"accurate")
        self.assertEqual(recommend(report,installed,"reasoning","speed")["recommended"]["model"],"fast")
        self.assertIsNone(recommend(report,{},"reasoning")["recommended"])
        self.assertFalse(recommend(report,installed,"reasoning")["configuration_changed"])
