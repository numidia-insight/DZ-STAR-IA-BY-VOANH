import importlib.util
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
spec=importlib.util.spec_from_file_location("build_candidate",Path(__file__).resolve().parents[1]/"tools/build_candidate.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class CandidateTests(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo";root.mkdir()
            def git(*args): return subprocess.check_output(["git","-C",str(root),*args])
            git("init");git("config","user.email","test@example.invalid");git("config","user.name","Test")
            (root/"app.py").write_text("print(1)")
            git("add","app.py");git("commit","-m","fixture")
            (root/"secret.txt").write_text("secret")
            lock=Path(d)/"lock";lock.write_text("fixture")
            wheels=Path(d)/"wheels";wheels.mkdir();(wheels/"test.whl").write_bytes(b"fixture")
            out=Path(d)/"candidate.zip"
            report=m.build(root,lock,wheels,out)
            with zipfile.ZipFile(out) as z:
                self.assertNotIn("secret.txt",z.namelist())
                self.assertEqual(report["files"]["app.py"]["sha256"],m.sha(z.read("app.py")))
            self.assertEqual(report["commit"],git("rev-parse","HEAD").decode().strip())
            with self.assertRaises(FileExistsError): m.build(root,lock,wheels,out)
