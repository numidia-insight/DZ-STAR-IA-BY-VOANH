"""Local role preferences, validated against current Ollama inventory."""
import sqlite3
from pathlib import Path
from contextlib import closing
from . import fleet

DB=Path.home()/"STARTRECK"/"model_preferences.sqlite"

def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB,timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS preferences(role TEXT PRIMARY KEY,model TEXT NOT NULL,digest TEXT NOT NULL)")
    return db

def save(role,model,digest):
    if role not in fleet.LOCAL_MODELS or not model or not digest or len(model)>200 or len(digest)>200:
        raise ValueError("Invalid preference")
    with closing(connect()) as db,db:
        db.execute("INSERT OR REPLACE INTO preferences VALUES(?,?,?)",(role,model,digest))

def restore(inventory):
    installed={(m["name"],m["digest"]) for m in inventory["models"] if not m["embedding"] and m["digest"]}
    applied={}
    skipped=[]
    with closing(connect()) as db:
        for role,model,digest in db.execute("SELECT role,model,digest FROM preferences"):
            if role in fleet.LOCAL_MODELS and (model,digest) in installed:
                fleet.LOCAL_MODELS[role]=model
                applied[role]=model
            else: skipped.append(role)
    return {"applied":applied,"skipped":skipped}
