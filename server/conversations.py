"""Opt-in local conversation history, separated by workspace."""
import sqlite3
import re
import time
from pathlib import Path
from contextlib import closing

ROOT=Path.home()/"STARTRECK"/"conversations"
def validate(workspace):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",workspace):
        raise ValueError("Invalid workspace")
    return workspace

def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/"history.sqlite")
    db.execute("PRAGMA secure_delete=ON")
    db.execute("CREATE TABLE IF NOT EXISTS turns (id INTEGER PRIMARY KEY, workspace TEXT NOT NULL, created INTEGER, prompt TEXT, answer TEXT)")
    return db

def append(workspace,prompt,answer):
    validate(workspace)
    if not prompt.strip() or len(prompt)>12000 or not isinstance(answer,str):
        raise ValueError("Invalid turn")
    with closing(connect()) as db, db:
        db.execute("INSERT INTO turns(workspace,created,prompt,answer) VALUES (?,?,?,?)",(workspace,int(time.time()),prompt,answer[:24000]))

def history(workspace):
    validate(workspace)
    with closing(connect()) as db:
        rows=db.execute("SELECT prompt,answer FROM turns WHERE workspace=? ORDER BY id DESC LIMIT 20",(workspace,)).fetchall()
    return [{"prompt":p,"answer":a} for p,a in reversed(rows)]

def context(workspace):
    result=[]
    budget=16000
    for row in reversed(history(workspace)):
        n=len(row["prompt"])+len(row["answer"])
        if n>budget: break
        result[0:0]=[{"role":"user","content":row["prompt"]},{"role":"assistant","content":row["answer"]}]
        budget-=n
    return result

def inventory():
    with closing(connect()) as db:
        return [{"workspace":w,"turns":n} for w,n in db.execute("SELECT workspace,count(*) FROM turns GROUP BY workspace ORDER BY workspace LIMIT 100")]

def clear(workspace):
    validate(workspace)
    with closing(connect()) as db, db:
        db.execute("DELETE FROM turns WHERE workspace=?",(workspace,))
