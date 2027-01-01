"""Explicit local recurring text missions. UTC cadence; no external actions."""
import argparse
import asyncio
import json
import sqlite3
import time
import uuid
from pathlib import Path
from contextlib import closing
from . import autonomy, fleet, mission_store

ROOT=Path.home()/"STARTRECK"/"automation"
CADENCE={"daily":86400,"weekly":604800,"every30days":2592000}

def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/"schedule.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, goal TEXT, cadence TEXT, due INTEGER, enabled INTEGER, last_mission TEXT, status TEXT)")
    return db

def add(goal,cadence,now=None):
    if cadence not in CADENCE or not goal.strip() or len(goal)>12000:
        raise ValueError("Invalid schedule")
    mid=uuid.uuid4().hex
    with closing(connect()) as db, db:
        db.execute("INSERT INTO jobs VALUES (?,?,?,?,1,NULL,'pending')",(mid,goal,cadence,int(time.time() if now is None else now)+CADENCE[cadence]))
    return mid

def inventory():
    with closing(connect()) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute("SELECT * FROM jobs ORDER BY due LIMIT 100")]

def disable(mid):
    with closing(connect()) as db, db:
        db.execute("UPDATE jobs SET enabled=0 WHERE id=?",(mid,))

def recover():
    """Operator only: use after confirming no scheduler process is active."""
    with closing(connect()) as db, db:
        db.execute("UPDATE jobs SET status='interrupted' WHERE status='running'")

def claim(now):
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT id,goal,cadence FROM jobs WHERE enabled=1 AND due<=? AND status!='running' AND NOT EXISTS(SELECT 1 FROM jobs WHERE status='running') ORDER BY due LIMIT 1",(now,)).fetchone()
        if row:
            db.execute("UPDATE jobs SET status='running',due=? WHERE id=?",(now+CADENCE[row[2]],row[0]))
        return row

async def tick():
    if fleet.PROVIDER!="ollama": raise RuntimeError("Local provider required")
    row=claim(int(time.time()))
    if not row: return None
    mid,goal,_=row
    state=None
    status="interrupted"
    try:
        state=mission_store.create(goal)
        fleet.FLOTTE.charger()
        await autonomy.execute(goal,state=state)
        status="completed"
        return state["id"]
    finally:
        with closing(connect()) as db, db:
            db.execute("UPDATE jobs SET status=?,last_mission=? WHERE id=?",(status,state["id"] if state else None,mid))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("add");a.add_argument("goal");a.add_argument("cadence",choices=CADENCE)
    sub.add_parser("list");sub.add_parser("tick");sub.add_parser("recover")
    a=sub.add_parser("disable");a.add_argument("id")
    args=p.parse_args()
    if args.cmd=="add": print(add(args.goal,args.cadence))
    elif args.cmd=="list": print(json.dumps(inventory(),ensure_ascii=False,indent=2))
    elif args.cmd=="disable": disable(args.id)
    elif args.cmd=="recover": recover()
    else: print(asyncio.run(tick()))
