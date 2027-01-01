"""Explicit backup to an existing trusted directory; no automatic network discovery."""
import argparse
import hashlib
import json
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone
from . import knowledge, mission_store

def backup(destination):
    dest=Path(destination).resolve(strict=True)
    if not dest.is_dir(): raise ValueError("Destination must be a directory")
    name="numidia-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".zip"
    target=dest/name
    with tempfile.TemporaryDirectory() as d:
        files=[]
        db=knowledge.ROOT/"index.sqlite"
        if db.is_file():
            copy=Path(d)/"index.sqlite"
            with closing(sqlite3.connect(db)) as src, closing(sqlite3.connect(copy)) as dst:
                src.backup(dst)
            files.append((copy,"knowledge/index.sqlite"))
        if mission_store.ROOT.exists():
            for p in mission_store.ROOT.glob("*.json"):
                if p.is_file() and not p.is_symlink():
                    files.append((p,"missions/"+p.name))
        manifest={}
        try:
            with target.open("xb") as out:
                with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
                    for p,arc in files:
                        data=p.read_bytes()
                        manifest[arc]=hashlib.sha256(data).hexdigest()
                        z.writestr(arc,data)
                    z.writestr("manifest.json",json.dumps(manifest,indent=2))
        except Exception:
            # Leave any partial archive for explicit operator inspection.
            raise
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("destination")
    print(backup(p.parse_args().destination))
