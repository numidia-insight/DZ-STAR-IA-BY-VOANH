import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import knowledge_graph as g

class GraphTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d, patch.object(g,"ROOT",Path(d)):
            i=g.propose("alpha","A","relates","B","doc","quote")
            self.assertEqual(i,g.propose("alpha","A","relates","B","doc","quote"))
            self.assertEqual(g.search("alpha"),[])
            self.assertEqual(len(g.search("alpha",accepted_only=False)),1)
            self.assertFalse(g.review("beta",i,"accepted"))
            self.assertTrue(g.review("alpha",i,"accepted"))
            self.assertEqual(g.search("alpha","A")[0]["evidence"],"quote")
            self.assertEqual(g.search("beta"),[])
            self.assertTrue(g.remove("alpha",i))
            self.assertEqual(g.search("alpha"),[])
    def test_invalid(self):
        with self.assertRaises(ValueError): g.propose("alpha","A","relates","B","","quote")
