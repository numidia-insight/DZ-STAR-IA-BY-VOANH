"""Explicit local model comparison, no downloads or configuration changes."""
import argparse
import asyncio
import json
import statistics
import time
import httpx
from . import evaluation, fleet, inference_gate, model_manager

EXTRA_CASES=[
    ("logic_chain","Return only yes or no: If P implies Q and Q is false, can P be true?","no"),
    ("arithmetic_percent","Return only the integer: 15 percent of 240.","36"),
    ("coding_slice","Return only the output of Python: print('NUMIDIA'[1:4])","UMI"),
    ("coding_dict","Return only the integer: len({'a':1,'b':2,'a':3})","2"),
    ("french_agreement","Réponds uniquement par le féminin pluriel de national.","nationales"),
    ("arabic_antonym","اكتب فقط ضد كلمة طويل","قصير"),
    ("extraction_date","Le rendez-vous initial du 12 mai est reporté au 18 juin. Réponds uniquement avec la nouvelle date au format JJ/MM.","18/06"),
    ("format_json","Return only the JSON boolean literal for a negative answer.","false"),
]
GROUPS={"arithmetic":"reasoning","logic":"reasoning","reasoning":"reasoning","logic_chain":"reasoning","arithmetic_percent":"reasoning","coding":"coding","coding_slice":"coding","coding_dict":"coding","french":"french","french_agreement":"french","arabic":"arabic","arabic_antonym":"arabic","format":"instruction","format_json":"instruction","extraction":"instruction","extraction_date":"instruction"}

def breakdown(rows):
    groups={}
    for row in rows:
        group=GROUPS[row["case"]]
        g=groups.setdefault(group,{"passed":0,"total":0})
        g["total"]+=1
        g["passed"]+=int(row["passed"])
    return groups

async def compare(names):
    if fleet.PROVIDER!="ollama": raise RuntimeError("Local provider required")
    if not 1<=len(names)<=4 or len(set(names))!=len(names): raise ValueError("Select one to four distinct models")
    inventory=await model_manager.inventory()
    installed={m["name"]:m for m in inventory["models"] if not m["embedding"]}
    if any(n not in installed for n in names): raise ValueError("Model not installed")
    results=[]
    async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=120) as client:
        for name in names:
            rows=[]
            for case,prompt,expected in evaluation.CASES+EXTRA_CASES:
                start=time.monotonic()
                try:
                    async with inference_gate.gate():
                        r=await client.post("http://127.0.0.1:11434/api/chat",json={"model":name,"messages":[{"role":"user","content":prompt}],"stream":False,"options":{"temperature":0,"num_predict":256,"seed":42}})
                        r.raise_for_status()
                        data=r.json()
                    count=data.get("eval_count",0);duration=data.get("eval_duration",0)
                    rate=count*1e9/duration if isinstance(count,int) and count>=0 and isinstance(duration,int) and duration>0 else None
                    rows.append({"case":case,"passed":evaluation.score(data["message"]["content"],expected),"seconds":round(time.monotonic()-start,3),"tokens_per_second":rate})
                except (httpx.HTTPError,ValueError,KeyError,TypeError,TimeoutError):
                    rows.append({"case":case,"passed":False,"error":"inference_failed","seconds":round(time.monotonic()-start,3),"tokens_per_second":None})
            rates=[r["tokens_per_second"] for r in rows if r["tokens_per_second"] is not None]
            results.append({"model":name,"digest":installed[name]["digest"],"passed":sum(r["passed"] for r in rows),"total":len(rows),"median_tokens_per_second":statistics.median(rates) if rates else None,"cases":rows,"categories":breakdown(rows),"median_seconds":statistics.median(r["seconds"] for r in rows)})
    return {"results":results,"configuration_changed":False,"scope":"16 deterministic exact-match cases; not general intelligence ranking"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("models",nargs="+")
    p.add_argument("--recommend",choices=sorted(set(GROUPS.values())))
    p.add_argument("--policy",choices=["accuracy","speed"],default="accuracy")
    args=p.parse_args()
    async def execute():
        report=await compare(args.models)
        if args.recommend:
            from .adaptive import recommend
            current=await model_manager.inventory()
            report["recommendation"]=recommend(report,{m["name"]:m["digest"] for m in current["models"] if not m["embedding"]},args.recommend,args.policy)
        return report
    print(json.dumps(asyncio.run(execute()),ensure_ascii=False,indent=2))
