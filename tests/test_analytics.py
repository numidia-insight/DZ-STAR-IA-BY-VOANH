import unittest
from server.analytics import profile

class AnalyticsTests(unittest.TestCase):
    def test_numeric(self):
        r=profile("name;value\na;1\nb;3\na;\n",";")
        self.assertEqual(r["rows"],3)
        self.assertEqual(r["columns"][1]["mean"],2)
        self.assertEqual(r["columns"][1]["missing"],1)
        self.assertEqual(r["columns"][0]["top_values"][0]["count"],2)
    def test_invalid(self):
        with self.assertRaises(ValueError): profile("a,a\n1,2")
        with self.assertRaises(ValueError): profile("a,b\n1")
    def test_nonfinite(self):
        self.assertEqual(profile("a\nNaN")["columns"][0]["type"],"text")
