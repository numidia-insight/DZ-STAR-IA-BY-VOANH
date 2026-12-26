import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import procedures as p

class ProceduresTests(unittest.TestCase):
    def test_revision(self):
        with tempfile.TemporaryDirectory() as d,patch.object(p,"ROOT",Path(d)):
            a=p.propose("private","Method","Step one","Operator")
            self.assertFalse(p.review("other",a,"accepted"))
            self.assertTrue(p.review("private",a,"accepted"))
            with self.assertRaises(ValueError): p.propose("other","Method","New","Operator",a)
            b=p.propose("private","Method","Step two","Operator",a)
            self.assertEqual(p.inventory("private")[0]["status"],"proposed")
            p.review("private",b,"accepted")
            self.assertEqual([r["status"] for r in p.inventory("private")],["accepted","revoked"])
            self.assertEqual(p.inventory("other"),[])
