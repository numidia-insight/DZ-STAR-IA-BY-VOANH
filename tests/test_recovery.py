import tempfile
import sqlite3
import unittest
import zipfile
from pathlib import Path
from contextlib import closing
from server import recovery

class RecoveryTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"original"
            p=root/"conversations/history.sqlite"
            p.parent.mkdir(parents=True)
            with closing(sqlite3.connect(p)) as db, db:
                db.execute("CREATE TABLE sample (value TEXT)")
                db.execute("INSERT INTO sample VALUES ('private')")
            archive=Path(d)/"backup.zip"
            recovery.snapshot(archive,root)
            target=Path(d)/"restored"
            recovery.restore(archive,target)
            with closing(sqlite3.connect(target/"conversations/history.sqlite")) as db:
                self.assertEqual(db.execute("SELECT value FROM sample").fetchone()[0],"private")
            with self.assertRaises(FileExistsError): recovery.restore(archive,target)
    def test_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            archive=Path(d)/"bad.zip"
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("../bad","bad")
                z.writestr("manifest.json","{}")
            with self.assertRaises(ValueError): recovery.restore(archive,Path(d)/"target")


    def test_queue_and_journal_roundtrip(self):
        from unittest.mock import patch
        from server import job_queue as q
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"original"
            with patch.object(q,"DB",root/"jobs.sqlite"):
                ident=q.submit("fact_check",{"claim":"Example"},8)
                q.claim()
                q.log_event("started",ident)
                archive=Path(d)/"backup.zip"
                recovery.snapshot(archive,root)
            target=Path(d)/"restored"
            recovery.restore(archive,target)
            with patch.object(q,"DB",target/"jobs.sqlite"):
                self.assertEqual(q.result(ident)["state"],"running")
                self.assertEqual(q.event_history()[0]["job_id"],ident)
                self.assertEqual(q.recover_stopped_worker(),1)
                self.assertTrue(q.transition(ident,"retry"))
                self.assertEqual(q.claim()["id"],ident)
                q.finish(ident,{"verified":False})
                self.assertEqual(q.result(ident)["state"],"completed")
