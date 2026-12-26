"""Private local mission checkpoints; no automatic execution."""
import json
import os
import re
import tempfile
import uuid
from pathlib import Path

ROOT=Path.home()/"STARTRECK"/"missions"
def path_for(mid):
    if not re.fullmatch(r"[a-f0-9]{32}",mid):
        raise ValueError("Invalid mission identifier")
    return ROOT/(mid+".json")

def save(state):
    path=path_for(state["id"])
    ROOT.mkdir(parents=True,exist_ok=True)
    data=json.dumps(state,ensure_ascii=False)
    if len(data.encode("utf-8"))>2*1024*1024:
        raise ValueError("Checkpoint too large")
    fd,tmp=tempfile.mkstemp(dir=ROOT)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def load(mid):
    with path_for(mid).open(encoding="utf-8") as f:
        return json.load(f)

def create(goal):
    state={"id":uuid.uuid4().hex,"goal":goal,"status":"pending","plan":[],"results":[]}
    save(state)
    return state

def inventory():
    if not ROOT.exists(): return []
    items=[]
    for p in sorted(ROOT.glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True)[:100]:
        try:
            s=load(p.stem)
            items.append({"id":s["id"],"status":s["status"],"goal":s["goal"][:160],"completed":len(s["results"])})
        except (ValueError,OSError,KeyError): continue
    return items
