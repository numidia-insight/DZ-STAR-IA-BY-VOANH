import unittest
from server import model_compare as m,evaluation

class ModelCompareTests(unittest.TestCase):
    def test_categories(self):
        cases=evaluation.CASES+m.EXTRA_CASES
        self.assertEqual(len(cases),16)
        self.assertEqual(len({c[0] for c in cases}),16)
        rows=[{"case":c[0],"passed":i%2==0} for i,c in enumerate(cases)]
        result=m.breakdown(rows)
        self.assertEqual(sum(g["total"] for g in result.values()),16)
        self.assertEqual(sum(g["passed"] for g in result.values()),8)
        self.assertEqual(set(result),{"reasoning","coding","french","arabic","instruction"})
