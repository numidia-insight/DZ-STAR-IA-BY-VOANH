"""Coordinator-side reservation primitive; no remote dispatch."""
import sqlite3
import json
import secrets
import re
import time
from pathlib import Path
from contextlib import closing
DB=Path.home()/"STARTRECK"/"grid_leases.sqlite"
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=10)
    c.execute("CREATE TABLE IF NOT EXISTS leases(job TEXT PRIMARY KEY,node TEXT NOT NULL,token TEXT NOT NULL,expires REAL NOT NULL,state TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS results(job TEXT PRIMARY KEY, payload TEXT NOT NULL, completed REAL NOT NULL)")
    return c
def reserve(job,node,ttl=240):
    if not re.fullmatch(r"[a-f0-9]{32}",job) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,63}",node): raise ValueError("Invalid identity")
    if type(ttl) is not int or not 30<=ttl<=600: raise ValueError("Invalid lease duration")
    with closing(connect()) as c,c:
        c.execute("BEGIN IMMEDIATE")
        now=time.time()
        c.execute("UPDATE leases SET state='interrupted' WHERE state='active' AND expires<=?",(now,))
        if c.execute("SELECT 1 FROM leases WHERE job=? AND state IN ('active','completed','interrupted')",(job,)).fetchone(): return None
        if c.execute("SELECT 1 FROM leases WHERE node=? AND state IN ('active','interrupted')",(node,)).fetchone(): return None
        token=secrets.token_hex(32)
        c.execute("INSERT OR REPLACE INTO leases VALUES(?,?,?,?,?)",(job,node,token,now+ttl,"active"))
        return token
def finish(job,node,token,result=None):
    payload=json.dumps(result,ensure_ascii=False,allow_nan=False) if result is not None else None
    if payload is not None and len(payload.encode('utf-8'))>500000: raise ValueError('Result too large')
    with closing(connect()) as c,c:
        c.execute("BEGIN IMMEDIATE")
        changed=c.execute("UPDATE leases SET state='completed' WHERE job=? AND node=? AND token=? AND state='active' AND expires>?",(job,node,token,time.time())).rowcount==1
        if changed and payload is not None:
            c.execute("INSERT INTO results VALUES(?,?,?)",(job,payload,time.time()))
        return changed
def recover(job,confirmed_stopped=False):
    if confirmed_stopped is not True: raise ValueError("Confirm previous execution stopped")
    with closing(connect()) as c,c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("UPDATE leases SET state='interrupted' WHERE state='active' AND expires<=?",(time.time(),))
        return c.execute("UPDATE leases SET state='retryable' WHERE job=? AND state='interrupted'",(job,)).rowcount==1


def result(job):
    with closing(connect()) as c:
        row=c.execute("SELECT payload FROM results WHERE job=?",(job,)).fetchone()
        return json.loads(row[0]) if row else None

def history():
    with closing(connect()) as c:
        return [{"id":j,"node":n,"state":s,"expires":e,"has_result":bool(r)} for j,n,s,e,r in c.execute("SELECT leases.job,node,state,expires,results.job FROM leases LEFT JOIN results ON leases.job=results.job ORDER BY expires DESC LIMIT 200")]
