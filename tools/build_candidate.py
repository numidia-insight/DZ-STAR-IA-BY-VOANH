"""Build an unsigned candidate from tracked files, reviewed lock and wheelhouse."""
import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

def sha(data): return hashlib.sha256(data).hexdigest()

def build(root,lock,wheels,destination):
    root=Path(root).resolve()
    destination=Path(destination)
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args])
    commit=git("rev-parse","HEAD").decode().strip()
    if not re.fullmatch(r"[a-f0-9]{40}",commit): raise ValueError("Invalid commit")
    files={}
    for raw in git("ls-tree","-r","-z",commit).split(b"\0"):
        if not raw: continue
        meta,name=raw.split(b"\t",1)
        mode,kind,oid=meta.decode().split()
        path=name.decode("utf-8")
        if mode not in {"100644","100755"} or kind!="blob": raise ValueError("Unsupported tracked object")
        if path.startswith(".github/"): continue
        p=PurePosixPath(path)
        if p.is_absolute() or ".." in p.parts or "\\" in path or ":" in path: raise ValueError("Unsafe path")
        if path in {"manifest.json","requirements-windows.lock"} or path.startswith("wheelhouse/"): raise ValueError("Reserved path")
        files[path]=git("cat-file","blob",oid)
    files["requirements-windows.lock"]=Path(lock).read_bytes()
    wheelpaths=sorted(Path(wheels).glob("*.whl"))
    if not wheelpaths: raise ValueError("Empty wheelhouse")
    for p in wheelpaths:
        if p.is_symlink() or not p.is_file(): raise ValueError("Invalid wheel")
        files["wheelhouse/"+p.name]=p.read_bytes()
    manifest={"version":"1.0.0-rc1","commit":commit,"signed":False,"files":{k:{"sha256":sha(v),"bytes":len(v)} for k,v in sorted(files.items())}}
    with zipfile.ZipFile(destination,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in sorted(files.items()): z.writestr(k,v)
        z.writestr("manifest.json",json.dumps(manifest,indent=2))
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for x in ("root","lock","wheels","destination"): p.add_argument(x)
    a=p.parse_args()
    print(json.dumps(build(a.root,a.lock,a.wheels,a.destination),indent=2))
