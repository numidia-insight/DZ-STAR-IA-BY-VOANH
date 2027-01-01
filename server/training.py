"""Prepare local datasets only; never train, upload or modify model weights."""
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from contextlib import closing
from . import learning, conversations

SECRET=re.compile(r"(?i)(?:[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b(?:sk-|ghp_|github_pat_|AKIA)[a-z0-9_-]{8,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:password|mot de passe|api[_ -]?key|token)\s*[:=]\s*\S+)")
def normalized(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())

def prepare(workspace,destination):
    conversations.validate(workspace)
    destination=Path(destination)
    with closing(learning.connect()) as db:
        rows=db.execute("SELECT prompt,correction FROM examples WHERE workspace=? AND status='accepted' ORDER BY id LIMIT 10001",(workspace,)).fetchall()
    if len(rows)>10000: raise ValueError("Too many examples")
    groups={}
    flagged=0
    for p,c in rows:
        if SECRET.search(p) or SECRET.search(c):
            flagged+=1
            continue
        groups.setdefault(normalized(p),{}).setdefault(normalized(c),(p,c))
    clean=[(k,next(iter(v.values()))) for k,v in groups.items() if len(v)==1]
    conflicts=sum(len(v)>1 for v in groups.values())
    if len(clean)<10: raise ValueError("At least ten distinct clean examples required")
    clean.sort(key=lambda x:hashlib.sha256(x[0].encode()).hexdigest())
    n=max(1,len(clean)//5)
    destination.mkdir()
    manifest={"workspace":workspace,"flagged_rows":flagged,"conflicting_prompts":conflicts,"human_review_required":True,"trained":False,"files":{}}
    for name,items in (("validation.jsonl",clean[:n]),("train.jsonl",clean[n:])):
        data="".join(json.dumps({"messages":[{"role":"user","content":p},{"role":"assistant","content":c}]},ensure_ascii=False)+"\n" for _,(p,c) in items).encode("utf-8")
        with (destination/name).open("xb") as f: f.write(data)
        manifest["files"][name]={"count":len(items),"sha256":hashlib.sha256(data).hexdigest()}
    with (destination/"manifest.json").open("x",encoding="utf-8") as f: json.dump(manifest,f,ensure_ascii=False,indent=2)
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("workspace")
    p.add_argument("destination")
    a=p.parse_args()
    print(json.dumps(prepare(a.workspace,a.destination),indent=2))
