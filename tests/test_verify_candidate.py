import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from tools.verify_candidate import verify

class VerifyCandidateTests(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"candidate.zip"
            commit="a"*40
            def build(name="README.md",data=b"test",digest=None):
                manifest={"commit":commit,"files":{name:{"bytes":len(data),"sha256":digest or hashlib.sha256(data).hexdigest()}}}
                with zipfile.ZipFile(p,"w") as z:
                    z.writestr(name,data)
                    z.writestr("manifest.json",json.dumps(manifest))
                return hashlib.sha256(p.read_bytes()).hexdigest()
            sha=build()
            self.assertTrue(verify(p,commit,sha)["integrity_verified"])
            self.assertFalse(verify(p,commit,sha)["signature_verified"])
            with self.assertRaises(ValueError): verify(p,commit,"0"*64)
            with self.assertRaises(ValueError): verify(p,"b"*40,sha)
            for name in ("../escape.txt","CON.txt","folder/file."):
                sha=build(name)
                with self.assertRaises(ValueError): verify(p,commit,sha)
            sha=build(digest="0"*64)
            with self.assertRaises(ValueError): verify(p,commit,sha)
