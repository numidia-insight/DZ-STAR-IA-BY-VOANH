import sqlite3
import tempfile
import unittest
from pathlib import Path
from server import resilience

class ResilienceTests(unittest.TestCase):
    def test_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"knowledge").mkdir()
            good=root/"knowledge/index.sqlite"
            db=sqlite3.connect(good);db.execute("CREATE TABLE t(x)");db.commit();db.close()
            bad=root/"knowledge/workspace-6162.sqlite";bad.write_bytes(b"corrupt")
            before=good.read_bytes()
            report=resilience.inspect(root)
            self.assertEqual(report["status"],"attention_required")
            self.assertEqual({r["status"] for r in report["databases"]},{"ok","unavailable_or_corrupt"})
            self.assertEqual(good.read_bytes(),before)
            self.assertEqual(bad.read_bytes(),b"corrupt")
            self.assertFalse(report["repair_performed"])
