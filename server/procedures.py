"""Reviewed procedural memory. Text is advisory, never executable policy."""
import sqlite3
import time
from pathlib import Path
from contextlib import closing
from .conversations import validate

ROOT=Path.home()/"STARTRECK"/"procedures"

def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/"memory.sqlite")
    db.row_factory=sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS procedures(id INTEGER PRIMARY KEY, workspace TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL, status TEXT NOT NULL, previous INTEGER, created INTEGER NOT NULL)")
    return db

def propose(workspace,title,body,source,previous=None):
    validate(workspace)
    for value,limit in ((title,200),(body,12000),(source,1000)):
        if not isinstance(value,str) or not value.strip() or len(value)>limit: raise ValueError("Invalid procedure")
    with closing(connect()) as db,db:
        if previous is not None and not db.execute("SELECT id FROM procedures WHERE workspace=? AND id=?",(workspace,previous)).fetchone(): raise ValueError("Unknown revision")
        return db.execute("INSERT INTO procedures(workspace,title,body,source,status,previous,created) VALUES(?,?,?,?,'proposed',?,?)",(workspace,title,body,source,previous,int(time.time()))).lastrowid

def review(workspace,identifier,status):
    validate(workspace)
    if status not in {"accepted","rejected","revoked"}: raise ValueError("Invalid status")
    with closing(connect()) as db,db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT previous FROM procedures WHERE workspace=? AND id=?",(workspace,identifier)).fetchone()
        if row is None: return False
        if status=="accepted" and row["previous"] is not None:
            db.execute("UPDATE procedures SET status='revoked' WHERE workspace=? AND id=? AND status='accepted'",(workspace,row["previous"]))
        db.execute("UPDATE procedures SET status=? WHERE workspace=? AND id=?",(status,workspace,identifier))
        return True

def inventory(workspace):
    validate(workspace)
    with closing(connect()) as db:
        return [dict(r) for r in db.execute("SELECT * FROM procedures WHERE workspace=? ORDER BY id DESC LIMIT 100",(workspace,))]
