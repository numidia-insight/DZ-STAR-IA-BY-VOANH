import unittest
from server.strategy import analyze

class StrategyTests(unittest.TestCase):
    def test_compromise(self):
        criteria=[{"name":"quality","weight":1,"direction":"benefit"},{"name":"cost","weight":1,"direction":"cost"}]
        alternatives=[{"name":"A","values":{"quality":10,"cost":10}},{"name":"B","values":{"quality":0,"cost":0}},{"name":"C","values":{"quality":6,"cost":4}}]
        scenarios=[{"name":"quality first","weights":{"quality":9,"cost":1}},{"name":"cost first","weights":{"quality":1,"cost":9}}]
        r=analyze(criteria,alternatives,scenarios)
        self.assertEqual([s["winners"] for s in r["scenarios"]],[["A"],["B"]])
        self.assertEqual(r["robustness"][0]["name"],"C")
        self.assertFalse(r["decision_approved"])
        with self.assertRaises(ValueError): analyze(criteria,alternatives,[{"name":"bad","weights":{"quality":1}}])
