import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import learning, training

class TrainingTests(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory() as d, patch.object(learning,"ROOT",Path(d)/"db"):
            def add(p,c,w="project",accepted=True):
                i=learning.propose(w,p,c)
                if accepted: learning.review(w,i,"accepted")
            for i in range(10): add("Question "+str(i),"Answer "+str(i))
            add(" QUESTION 0 ","Answer 0")
            add("conflict","one");add("conflict","two")
            add("Contact","person@example.com")
            add("unreviewed","hidden",accepted=False)
            add("other workspace","hidden",w="other")
            out=Path(d)/"dataset"
            r=training.prepare("project",out)
            self.assertEqual(r["flagged_rows"],1)
            self.assertEqual(r["conflicting_prompts"],1)
            self.assertEqual(r["files"]["train.jsonl"]["count"],8)
            self.assertEqual(r["files"]["validation.jsonl"]["count"],2)
            a=(out/"train.jsonl").read_text(encoding="utf-8")
            b=(out/"validation.jsonl").read_text(encoding="utf-8")
            self.assertFalse(set(a.splitlines())&set(b.splitlines()))
            self.assertNotIn("hidden",a+b)
            self.assertNotIn("example.com",a+b)
            with self.assertRaises(FileExistsError): training.prepare("project",out)
