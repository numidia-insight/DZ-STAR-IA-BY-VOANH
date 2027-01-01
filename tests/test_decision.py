import unittest
from server.decision import rank

class DecisionTests(unittest.TestCase):
    def test_rank(self):
        c=[{"name":"quality","weight":2,"direction":"benefit"},{"name":"price","weight":1,"direction":"cost"}]
        a=[{"name":"A","values":{"quality":10,"price":5}},{"name":"B","values":{"quality":5,"price":10}}]
        self.assertEqual(rank(c,a)["results"][0]["score"],100)
    def test_constant(self):
        self.assertEqual(rank([{"name":"x","weight":1,"direction":"cost"}],[{"name":"A","values":{"x":2}}])["results"][0]["score"],50)
    def test_invalid(self):
        with self.assertRaises(ValueError): rank([{"name":"x","weight":0,"direction":"cost"}],[{"name":"A","values":{"x":2}}])
