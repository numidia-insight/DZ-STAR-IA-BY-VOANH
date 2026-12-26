import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import sandbox_review

class ReviewTests(unittest.TestCase):
    def test_flags(self):
        r=sandbox_review.review("import subprocess\nexec('pass')")
        self.assertEqual(len(r["findings"]),2)
        self.assertFalse(r["approved"])
        self.assertFalse(r["executed"])
    def test_invalid(self):
        self.assertEqual(sandbox_review.review("def (")["syntax"],"invalid")
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d, patch.object(sandbox_review,"ROOT",Path(d)):
            a=sandbox_review.archive("x=1")
            b=sandbox_review.archive("x=1")
            self.assertEqual(a["id"],b["id"])
            self.assertEqual(len(list(Path(d).glob("*.json"))),1)
