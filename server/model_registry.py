"""Local candidate metadata registry; never activates or executes model artifacts."""
import hashlib
import sqlite3
import time
import re
from pathlib import Path
from contextlib import closing

ROOT=Path.home()/"STARTRECK"/"model_registry"
def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/"registry.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS candidates (id INTEGER PRIMARY KEY, name TEXT, base_model TEXT, artifact TEXT, digest TEXT, dataset_digest TEXT, status TEXT, review TEXT, created INTEGER, UNIQUE(name,digest))")
    return db

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def register(name,base_model,artifact,dataset_digest):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}",name) or not base_model.strip() or len(base_model)>200 or not re.fullmatch(r"[a-f0-9]{64}",dataset_digest):
        raise ValueError("Invalid metadata")
    p=Path(artifact)
    if p.is_symlink() or not p.is_file() or p.suffix.lower() not in {".gguf",".safetensors"}: raise ValueError("Invalid artifact")
    p=p.resolve(strict=True)
    checksum=digest(p)
    with closing(connect()) as db, db:
        return db.execute("INSERT INTO candidates(name,base_model,artifact,digest,dataset_digest,status,review,created) VALUES (?,?,?,?,?,'candidate','',?)",(name,base_model,str(p),checksum,dataset_digest,int(time.time()))).lastrowid

def review(candidate,status,notes):
    if status not in {"qualified","rejected","revoked"} or not notes.strip() or len(notes)>4000: raise ValueError("Invalid review")
    with closing(connect()) as db, db:
        row=db.execute("SELECT artifact,digest FROM candidates WHERE id=?",(candidate,)).fetchone()
        if row is None: raise ValueError("Unknown candidate")
        if status=="qualified" and digest(row[0])!=row[1]: raise ValueError("Artifact changed")
        db.execute("UPDATE candidates SET status=?,review=? WHERE id=?",(status,notes,candidate))

def inventory():
    with closing(connect()) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute("SELECT * FROM candidates ORDER BY id DESC LIMIT 100")]

if __name__=="__main__":
    import argparse
    import json
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="op",required=True)
    a=sub.add_parser("register")
    for field in ("name","base_model","artifact","dataset_digest"): a.add_argument(field)
    a=sub.add_parser("review")
    a.add_argument("id",type=int)
    a.add_argument("status",choices=["qualified","rejected","revoked"])
    a.add_argument("notes")
    sub.add_parser("list")
    args=p.parse_args()
    if args.op=="register": print(register(args.name,args.base_model,args.artifact,args.dataset_digest))
    elif args.op=="review": review(args.id,args.status,args.notes)
    else: print(json.dumps(inventory(),ensure_ascii=False,indent=2))
