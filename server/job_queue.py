"""Persistent local queue. No arbitrary commands, automatic retries or external actions."""
import sqlite3
import json
import uuid
import time
from pathlib import Path
from contextlib import contextmanager

DB=Path.home()/"STARTRECK"/"jobs.sqlite"
KINDS={"fact_check","editorial"}
MAX_PENDING=100

@contextmanager
def connection():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=10)
    c.row_factory=sqlite3.Row
    try:
        c.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,kind TEXT,payload TEXT,priority INTEGER,state TEXT,created REAL,updated REAL,result TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS worker_events(seq INTEGER PRIMARY KEY,time REAL,state TEXT,job_id TEXT)")
        c.commit()
        yield c
        c.commit()
    except BaseException:
        c.rollback()
        raise
    finally:
        c.close()

def submit(kind,payload,priority=5):
    if kind not in KINDS or type(priority) is not int or not 1<=priority<=10 or not isinstance(payload,dict): raise ValueError("Invalid job")
    raw=json.dumps(payload,ensure_ascii=False)
    if len(raw)>100000: raise ValueError("Payload too large")
    with connection() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running','interrupted')").fetchone()[0]>=MAX_PENDING: raise ValueError("Queue full")
        ident=uuid.uuid4().hex
        now=time.time()
        c.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,NULL)",(ident,kind,raw,priority,"queued",now,now))
    return ident

def claim():
    with connection() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM jobs WHERE state='running'").fetchone(): return None
        row=c.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY priority DESC,created,id LIMIT 1").fetchone()
        if row is None: return None
        c.execute("UPDATE jobs SET state='running',updated=? WHERE id=?",(time.time(),row["id"]))
        return {"id":row["id"],"kind":row["kind"],"payload":json.loads(row["payload"])}

def finish(ident,result=None,failed=False):
    raw=json.dumps(result,ensure_ascii=False)
    if len(raw)>2000000: raise ValueError("Result too large")
    with connection() as c:
        if c.execute("UPDATE jobs SET state=?,result=?,updated=? WHERE id=? AND state='running'",("failed" if failed else "completed",raw,time.time(),ident)).rowcount!=1: raise ValueError("Job not running")

def transition(ident,action):
    states={"cancel":("queued","cancelled"),"retry":("interrupted","queued")}
    if action not in states: raise ValueError("Invalid action")
    old,new=states[action]
    with connection() as c:
        return c.execute("UPDATE jobs SET state=?,updated=? WHERE id=? AND state=?",(new,time.time(),ident,old)).rowcount==1

def recover_stopped_worker():
    """Operator must first ensure all workers have stopped."""
    with connection() as c:
        return c.execute("UPDATE jobs SET state='interrupted',updated=? WHERE state='running'",(time.time(),)).rowcount

def inventory():
    with connection() as c:
        return [dict(r) for r in c.execute("SELECT id,kind,priority,state,created,updated FROM jobs ORDER BY created DESC LIMIT 200")]

def result(ident):
    with connection() as c:
        r=c.execute("SELECT state,result FROM jobs WHERE id=?",(ident,)).fetchone()
        if r is None: raise ValueError("Unknown job")
        return {"state":r["state"],"result":json.loads(r["result"]) if r["result"] else None}


def log_event(state,ident=None):
    if state not in {"completed","failed","deferred","worker_error","started","stopped"}: return
    with connection() as c:
        c.execute("INSERT INTO worker_events(time,state,job_id) VALUES(?,?,?)",(time.time(),state,ident))
        c.execute("DELETE FROM worker_events WHERE seq NOT IN (SELECT seq FROM worker_events ORDER BY seq DESC LIMIT 1000)")

def event_history():
    with connection() as c:
        return [dict(r) for r in c.execute("SELECT time,state,job_id FROM worker_events ORDER BY seq DESC LIMIT 100")]
