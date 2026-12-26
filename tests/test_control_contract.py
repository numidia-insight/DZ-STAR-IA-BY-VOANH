import re
import unittest
from pathlib import Path
from server.main import app

class ControlContract(unittest.TestCase):
    def test_dom_ids(self):
        html=(Path(__file__).resolve().parents[1]/"web/control.html").read_text(encoding="utf-8")
        ids=re.findall(r'\bid="([^"]+)"',html)
        self.assertEqual(len(ids),len(set(ids)))
        self.assertFalse(set(re.findall(r"\bel\('([^']+)'\)",html))-set(ids))
    def test_routes(self):
        routes={r.path for r in app.routes}
        for path in ("/control","/api/local/chat","/api/local/mission","/api/local/collective","/api/local/models","/api/local/performance","/api/local/office","/api/local/analytics","/api/local/decision"):
            self.assertIn(path,routes)
