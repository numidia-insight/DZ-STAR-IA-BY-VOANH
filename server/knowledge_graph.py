"""Local provenance graph. Proposed relations are not verified facts."""
import sqlite3
import time
from pathlib import Path
from contextlib import closing
from .conversations import validate

ROOT=Path.home()/"STARTRECK"/"graph"

def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/"graph.sqlite")
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA secure_delete=ON")
    db.execute("CREATE TABLE IF NOT EXISTS edges (id INTEGER PRIMARY KEY, workspace TEXT NOT NULL, subject TEXT NOT NULL, predicate TEXT NOT NULL, object TEXT NOT NULL, source TEXT NOT NULL, evidence TEXT NOT NULL, status TEXT NOT NULL, created INTEGER, UNIQUE(workspace,subject,predicate,object,source,evidence))")
    return db

def propose(workspace,subject,predicate,object_,source,evidence):
    validate(workspace)
    values=[subject,predicate,object_,source,evidence]
    if any(not isinstance(v,str) or not v.strip() or len(v)>2000 for v in values):
        raise ValueError("Invalid relation")
    values=[v.strip() for v in values]
    with closing(connect()) as db, db:
        db.execute("INSERT OR IGNORE INTO edges(workspace,subject,predicate,object,source,evidence,status,created) VALUES (?,?,?,?,?,?,'proposed',?)",(workspace,*values,int(time.time())))
        return db.execute("SELECT id FROM edges WHERE workspace=? AND subject=? AND predicate=? AND object=? AND source=? AND evidence=?",(workspace,*values)).fetchone()[0]

def review(workspace,edge_id,decision):
    validate(workspace)
    if decision not in {"accepted","rejected"}: raise ValueError("Invalid decision")
    with closing(connect()) as db, db:
        return bool(db.execute("UPDATE edges SET status=? WHERE workspace=? AND id=?",(decision,workspace,edge_id)).rowcount)

def search(workspace,term="",accepted_only=True):
    validate(workspace)
    if len(term)>200: raise ValueError("Query too long")
    with closing(connect()) as db:
        return [dict(r) for r in db.execute("SELECT * FROM edges WHERE workspace=? AND (?=0 OR status='accepted') AND (instr(lower(subject),lower(?))>0 OR instr(lower(object),lower(?))>0 OR instr(lower(predicate),lower(?))>0 OR ?='') ORDER BY id DESC LIMIT 100",(workspace,int(accepted_only),term,term,term,term))]

def remove(workspace,edge_id):
    validate(workspace)
    with closing(connect()) as db, db:
        return bool(db.execute("DELETE FROM edges WHERE workspace=? AND id=?",(workspace,edge_id)).rowcount)
