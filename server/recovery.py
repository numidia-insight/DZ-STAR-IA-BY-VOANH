"""Offline snapshot and recovery into a new directory. Stop all writers first."""
import hashlib
import json
import re
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

ROOT=Path.home()/"STARTRECK"
DATABASES={"grid_leases.sqlite","nodes.sqlite","model_preferences.sqlite","jobs.sqlite","procedures/memory.sqlite","model_registry/registry.sqlite","learning/examples.sqlite","knowledge/index.sqlite","conversations/history.sqlite","graph/graph.sqlite","evaluation/results.sqlite","automation/schedule.sqlite"}
LIMIT=128*1024*1024
MAX_FILES=2000

def is_database(name):
    return name in DATABASES or bool(re.fullmatch(r"knowledge/workspace-(?:[a-f0-9]{2}){1,64}\.sqlite",name))

def allowed(name):
    return is_database(name) or bool(re.fullmatch(r"(?:missions/[a-f0-9]{32}\.json|proposals/[a-f0-9]{64}\.json|exports/[a-f0-9]{32}\.(?:docx|xlsx|pdf|pptx))",name))

def snapshot(destination,root=None):
    root=Path(root or ROOT).absolute()
    destination=Path(destination)
    manifest={}
    total=0
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(Path(tmp)/"snapshot.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
            candidates=[root/n for n in sorted(DATABASES)]
            candidates.extend((root/"knowledge").glob("workspace-*.sqlite"))
            for folder in ("missions","proposals","exports"):
                candidates.extend((root/folder).glob("*"))
            for p in candidates:
                name=p.relative_to(root).as_posix()
                if not allowed(name) or not p.is_file() or p.is_symlink() or p.parent.is_symlink(): continue
                if len(manifest)>=MAX_FILES: raise ValueError("Too many files")
                if is_database(name):
                    copy=Path(tmp)/"db.sqlite"
                    with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(copy)) as dst:
                        src.backup(dst)
                    with copy.open("rb") as f: data=f.read(LIMIT-total+1)
                    copy.unlink()
                else:
                    with p.open("rb") as f: data=f.read(LIMIT-total+1)
                total+=len(data)
                if total>LIMIT: raise ValueError("Snapshot too large")
                manifest[name]=hashlib.sha256(data).hexdigest()
                z.writestr(name,data)
            z.writestr("manifest.json",json.dumps(manifest))
        with (Path(tmp)/"snapshot.zip").open("rb") as src, destination.open("xb") as dst:
            import shutil
            shutil.copyfileobj(src,dst)
    return destination

def restore(source,destination):
    destination=Path(destination).absolute()
    if destination.exists(): raise FileExistsError(destination)
    with zipfile.ZipFile(source) as z:
        entries=z.infolist()
        names=[e.filename for e in entries]
        if len(entries)>MAX_FILES+1 or len(set(names))!=len(names) or "manifest.json" not in names or sum(e.file_size for e in entries)>LIMIT+1024*1024:
            raise ValueError("Invalid archive")
        if any(n!="manifest.json" and not allowed(n) for n in names): raise ValueError("Forbidden archive path")
        manifest=json.loads(z.read("manifest.json"))
        if not isinstance(manifest,dict) or set(manifest)!=set(names)-{"manifest.json"}: raise ValueError("Invalid manifest")
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            stage=Path(tmp)/"verified"
            stage.mkdir()
            for name,digest in manifest.items():
                data=z.read(name)
                if hashlib.sha256(data).hexdigest()!=digest: raise ValueError("Checksum mismatch")
                p=stage/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data)
                if is_database(name):
                    with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as db:
                        if db.execute("PRAGMA quick_check").fetchall()!=[("ok",)]: raise ValueError("Invalid database")
            # Reserve destination exclusively; never replace an existing directory.
            destination.mkdir()
            import shutil
            for p in stage.iterdir(): shutil.move(str(p),str(destination/p.name))
    return destination

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="op",required=True)
    s=sub.add_parser("snapshot");s.add_argument("destination")
    r=sub.add_parser("restore");r.add_argument("source");r.add_argument("destination")
    a=p.parse_args()
    print(snapshot(a.destination) if a.op=="snapshot" else restore(a.source,a.destination))
