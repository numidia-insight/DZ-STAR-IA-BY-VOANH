"""Local evaluation with deterministic checks; no automatic model or code changes."""
import argparse
import asyncio
import json
import sqlite3
import time
from pathlib import Path
from contextlib import closing
from . import fleet

ROOT=Path.home()/"STARTRECK"/"evaluation"
CASES=[
    ("arithmetic","Return only the integer: 37 * 19","703"),
    ("logic","Return only yes or no: All A are B; no B are C. Can any A be C?","no"),
    ("format","Return only the word ALGERIA in lowercase.","algeria"),
    ("french","Réponds uniquement par le pluriel du mot cheval.","chevaux"),
    ("arabic","اكتب فقط جمع كلمة كتاب","كتب"),
    ("coding","Return only the output of Python: print(sum(range(5)))","10"),
    ("reasoning","Return only the integer: three boxes each contain 12 items; remove 7 items in total. How many remain?","29"),
    ("extraction","Texte : Le projet commence en avril et finit en juin. Réponds uniquement avec le mois de fin.","juin"),
]
def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/"results.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, created INTEGER, role TEXT, model TEXT, report TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY, created INTEGER, prompt TEXT, answer TEXT, correction TEXT)")
    return db

def score(answer,expected):
    return answer.strip().casefold()==expected.casefold()

async def benchmark(role,call=None):
    if fleet.PROVIDER!="ollama": raise RuntimeError("Local provider required")
    model=fleet.model_for(role)
    if call is None:
        fleet.FLOTTE.charger()
        call=fleet.FLOTTE.call
    rows=[]
    for name,prompt,expected in CASES:
        start=time.monotonic()
        try:
            answer=await asyncio.wait_for(call([{"role":"user","content":prompt}],role=role,max_tokens=256,temperature=0,segments=1),timeout=120)
            rows.append({"case":name,"passed":score(answer,expected),"answer":answer[:2000],"seconds":round(time.monotonic()-start,3)})
        except Exception:
            rows.append({"case":name,"passed":False,"error":"inference_failed","seconds":round(time.monotonic()-start,3)})
    report={"role":role,"model":model,"passed":sum(r["passed"] for r in rows),"total":len(rows),"cases":rows}
    with closing(connect()) as db, db:
        db.execute("INSERT INTO runs(created,role,model,report) VALUES (?,?,?,?)",(int(time.time()),role,model,json.dumps(report,ensure_ascii=False)))
    return report

def feedback(prompt,answer,correction):
    if any(not isinstance(s,str) or not s.strip() or len(s)>12000 for s in (prompt,answer,correction)):
        raise ValueError("Invalid feedback")
    with closing(connect()) as db, db:
        return db.execute("INSERT INTO feedback(created,prompt,answer,correction) VALUES (?,?,?,?)",(int(time.time()),prompt,answer,correction)).lastrowid

def history():
    with closing(connect()) as db:
        return [json.loads(r[0]) for r in db.execute("SELECT report FROM runs ORDER BY id DESC LIMIT 50")]

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("role",choices=list(fleet.LOCAL_MODELS))
    print(json.dumps(asyncio.run(benchmark(p.parse_args().role)),ensure_ascii=False,indent=2))
