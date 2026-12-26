"""Verify an unsigned archive against an independently supplied commit and SHA256."""
import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import PurePosixPath, Path

def hash_stream(f):
    h=hashlib.sha256()
    for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def verify(path,commit,archive_sha):
    if not re.fullmatch(r"[a-f0-9]{40}",commit) or not re.fullmatch(r"[a-f0-9]{64}",archive_sha): raise ValueError("Invalid expected identity")
    with Path(path).open("rb") as f:
        if hash_stream(f)!=archive_sha: raise ValueError("Archive hash mismatch")
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            infos=z.infolist()
            if len(infos)>10000 or sum(i.file_size for i in infos)>4*1024**3: raise ValueError("Archive limits exceeded")
            seen=set()
            for i in infos:
                n=i.filename
                p=PurePosixPath(n)
                if i.is_dir() or p.is_absolute() or any(not re.fullmatch(r"[a-zA-Z0-9_.-]+",part) or part in {".",".."} or part.endswith(".") or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?",part) for part in n.split("/")) or stat.S_ISLNK(i.external_attr>>16) or n.casefold() in seen:
                    raise ValueError("Unsafe archive entry")
                seen.add(n.casefold())
            if z.getinfo("manifest.json").file_size>4*1024**2: raise ValueError("Manifest too large")
            m=json.loads(z.read("manifest.json"))
            if m["commit"]!=commit: raise ValueError("Commit mismatch")
            files=m["files"]
            if set(files)!={i.filename for i in infos}-{"manifest.json"}: raise ValueError("File inventory mismatch")
            for n,v in files.items():
                if z.getinfo(n).file_size!=v["bytes"]: raise ValueError("Size mismatch")
                with z.open(n) as entry:
                    if hash_stream(entry)!=v["sha256"]: raise ValueError("File hash mismatch")
            return {"commit":commit,"files":len(files),"integrity_verified":True,"signature_verified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for x in ("archive","commit","sha256"): p.add_argument(x)
    a=p.parse_args()
    print(json.dumps(verify(a.archive,a.commit,a.sha256),indent=2))
