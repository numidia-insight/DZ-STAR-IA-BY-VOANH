import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from server import training_preflight

class PreflightTests(unittest.TestCase):
    def test_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def write(overlap=False):
                files={}
                for name,ids in (("train.jsonl",range(8)),("validation.jsonl",[0,9] if overlap else [8,9])):
                    data="".join(json.dumps({"messages":[{"role":"user","content":f"Question {i}"},{"role":"assistant","content":"Answer"}]})+"\n" for i in ids).encode()
                    (root/name).write_bytes(data)
                    files[name]={"count":len(ids),"sha256":hashlib.sha256(data).hexdigest()}
                (root/"manifest.json").write_text(json.dumps({"files":files}),encoding="utf-8")
            write()
            self.assertTrue(training_preflight.inspect(root)["integrity_verified"])
            (root/"train.jsonl").write_text("tampered")
            with self.assertRaises(ValueError): training_preflight.inspect(root)
            write(True)
            with self.assertRaises(ValueError): training_preflight.inspect(root)
