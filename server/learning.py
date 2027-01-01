"""Human-reviewed examples; no weight updates or automatic instruction promotion."""
import sqlite3
import re
import time
import unicodedata
from pathlib import Path
from contextlib import closing
from . import conversations

ROOT=Path.home()/"STARTRECK"/"learning"

def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/"examples.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS examples (id INTEGER PRIMARY KEY, workspace TEXT NOT NULL, prompt TEXT NOT NULL, correction TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL)")
    return db

def propose(workspace,prompt,correction):
    conversations.validate(workspace)
    if any(not isinstance(s,str) or not s.strip() or len(s)>12000 for s in (prompt,correction)): raise ValueError("Invalid example")
    with closing(connect()) as db, db:
        return db.execute("INSERT INTO examples(workspace,prompt,correction,status,created) VALUES (?,?,?,'proposed',?)",(workspace,prompt,correction,int(time.time()))).lastrowid

def review(workspace,example_id,status):
    conversations.validate(workspace)
    if status not in {"accepted","rejected","revoked"}: raise ValueError("Invalid status")
    with closing(connect()) as db, db:
        return db.execute("UPDATE examples SET status=? WHERE workspace=? AND id=?",(status,workspace,example_id)).rowcount==1

def inventory(workspace):
    conversations.validate(workspace)
    with closing(connect()) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute("SELECT * FROM examples WHERE workspace=? ORDER BY id DESC LIMIT 100",(workspace,))]

def normalized(text):
    return " ".join(unicodedata.normalize("NFKC",text).casefold().split())

def relevant(workspace,prompt):
    if not workspace: return []
    conversations.validate(workspace)
    terms=set(re.findall(r"\w{3,}",prompt.casefold()))
    if not terms: return []
    with closing(connect()) as db:
        rows=db.execute("SELECT id,prompt,correction FROM examples WHERE workspace=? AND status='accepted' ORDER BY id DESC LIMIT 500",(workspace,)).fetchall()
    groups={}
    for i,p,c in rows:
        groups.setdefault(normalized(p),set()).add(normalized(c))
    scored=[]
    seen=set()
    for i,p,c in rows:
        key=normalized(p)
        if len(groups[key])!=1 or key in seen: continue
        seen.add(key)
        words=set(re.findall(r"\w{3,}",p.casefold()))
        score=len(words&terms)/max(1,len(words|terms))
        if score>=0.35: scored.append((score,i,p,c))
    scored.sort(reverse=True)
    return [{"id":i,"prompt":p[:1500],"correction":c[:2000]} for _,i,p,c in scored[:3]]
