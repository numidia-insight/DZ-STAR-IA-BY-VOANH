"""Read-only training preflight. No model loading, training or network access."""
import argparse
import hashlib
import json
from pathlib import Path
from .training import normalized, SECRET

MAX_BYTES=128*1024*1024

def inspect(directory):
    directory=Path(directory)
    manifest_path=directory/"manifest.json"
    if manifest_path.is_symlink() or manifest_path.stat().st_size>1024*1024:
        raise ValueError("Invalid manifest")
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    if set(manifest["files"])!={"train.jsonl","validation.jsonl"}:
        raise ValueError("Unexpected dataset inventory")
    sets={}
    report={}
    for name in ("train.jsonl","validation.jsonl"):
        path=directory/name
        if path.is_symlink() or path.stat().st_size>MAX_BYTES: raise ValueError("Invalid dataset file")
        raw=path.read_bytes()
        meta=manifest["files"][name]
        if hashlib.sha256(raw).hexdigest()!=meta["sha256"]: raise ValueError("Dataset checksum mismatch")
        prompts=set()
        count=0
        for line in raw.decode("utf-8").splitlines():
            row=json.loads(line)
            messages=row["messages"]
            if len(messages)!=2 or [m["role"] for m in messages]!=["user","assistant"]: raise ValueError("Invalid message roles")
            p,c=[m["content"] for m in messages]
            if any(not isinstance(s,str) or not s.strip() or len(s)>12000 or SECRET.search(s) for s in (p,c)): raise ValueError("Invalid or sensitive example")
            key=normalized(p)
            if key in prompts: raise ValueError("Duplicate prompt")
            prompts.add(key);count+=1
        if count!=meta["count"] or not count: raise ValueError("Invalid example count")
        sets[name]=prompts
        report[name]={"count":count,"sha256":meta["sha256"]}
    if sets["train.jsonl"] & sets["validation.jsonl"]: raise ValueError("Training/validation overlap")
    if sum(len(s) for s in sets.values())<10: raise ValueError("Insufficient examples")
    return {"integrity_verified":True,"files":report,"human_review_required":True,"training_authorized":False,"trained":False}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory")
    print(json.dumps(inspect(p.parse_args().directory),indent=2))
