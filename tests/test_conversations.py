import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import conversations as c

class ConversationTests(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as d, patch.object(c,"ROOT",Path(d)):
            c.append("alpha","hello","world")
            c.append("beta","private","secret")
            self.assertEqual(c.context("alpha"),[{"role":"user","content":"hello"},{"role":"assistant","content":"world"}])
            c.clear("alpha")
            self.assertEqual(c.history("alpha"),[])
            self.assertEqual(len(c.history("beta")),1)
    def test_invalid(self):
        with self.assertRaises(ValueError): c.validate("../private")
    def test_budget(self):
        with tempfile.TemporaryDirectory() as d, patch.object(c,"ROOT",Path(d)):
            c.append("alpha","a","b"*20000)
            self.assertEqual(c.context("alpha"),[])
