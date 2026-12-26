import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import learning,recovery

class LearningConflictTests(unittest.TestCase):
    def test_conflict(self):
        with tempfile.TemporaryDirectory() as d, patch.object(learning,"ROOT",Path(d)):
            p="Explain the local network policy"
            for c in ("allow","deny"):
                i=learning.propose("cyber",p,c)
                learning.review("cyber",i,"accepted")
            self.assertEqual(learning.relevant("cyber",p),[])
            learning.review("cyber",i,"revoked")
            self.assertEqual(len(learning.relevant("cyber",p)),1)
    def test_workspace_backup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"root";(root/"knowledge").mkdir(parents=True)
            name="knowledge/workspace-6162.sqlite"
            db=sqlite3.connect(root/name)
            db.execute("CREATE TABLE sample (x TEXT)")
            db.execute("INSERT INTO sample VALUES ('test')")
            db.commit();db.close()
            archive=Path(d)/"snapshot.zip"
            recovery.snapshot(archive,root)
            target=Path(d)/"restored"
            recovery.restore(archive,target)
            db=sqlite3.connect(target/name)
            try: self.assertEqual(db.execute("SELECT x FROM sample").fetchone(),("test",))
            finally: db.close()
