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
        for path in ("/control","/api/local/chat","/api/local/mission","/api/local/collective","/api/local/models","/api/local/performance","/api/local/office","/api/local/analytics","/api/local/decision","/api/local/resilience","/api/local/network-audit","/api/local/sources","/api/local/research"):
            self.assertIn(path,routes)

    def test_navigation(self):
        html=(Path(__file__).resolve().parents[1]/"web/control.html").read_text(encoding="utf-8")
        ids=set(re.findall(r'\bid="([^"]+)"',html))
        targets=set(re.findall(r'href="#([^"]+)"',html))
        self.assertGreaterEqual(len(targets),21)
        self.assertFalse(targets-ids)

    def test_workspace_controls(self):
        html=(Path(__file__).resolve().parents[1]/"web/control.html").read_text(encoding="utf-8")
        self.assertIn("/api/local/sources?workspace=",html)
        self.assertIn("prompt:el('researchQuestion').value,workspace:",html)
        self.assertIn("refreshSecurity",html)

    def test_graph_panel(self):
        html=(Path(__file__).resolve().parents[1]/"web/control.html").read_text(encoding="utf-8")
        self.assertIn("graphCanvas",html)
        self.assertIn("accepted_only=true",html)
        self.assertIn("e.evidence",html)

    def test_integrated_engines(self):
        html=(Path(__file__).resolve().parents[1]/"web/control.html").read_text(encoding="utf-8")
        routes={r.path for r in app.routes}
        for path in ("/api/local/fusion","/api/local/semantic","/api/local/strategy"):
            self.assertIn(path,routes)
            self.assertIn(path,html)


    def test_command_center(self):
        html=(Path(__file__).resolve().parents[1]/"web/control.html").read_text(encoding="utf-8")
        routes={r.path for r in app.routes}
        for path in ("/api/local/jobs","/api/local/jobs/run-one","/api/local/continuous","/api/local/continuous/start","/api/local/continuous/stop","/api/local/studio/video","/api/local/editorial","/api/local/fact-check"):
            self.assertIn(path,routes)
        self.assertIn('<section id="jobsPanel">',html)
