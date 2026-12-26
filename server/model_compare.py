"""Explicit local model comparison, no downloads or configuration changes."""
import argparse
import asyncio
import json
import statistics
import time
import httpx
from . import evaluation, fleet, inference_gate, model_manager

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
            for case,prompt,expected in evaluation.CASES:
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
            results.append({"model":name,"digest":installed[name]["digest"],"passed":sum(r["passed"] for r in rows),"total":len(rows),"median_tokens_per_second":statistics.median(rates) if rates else None,"cases":rows})
    return {"results":results,"configuration_changed":False,"scope":"small exact-match benchmark; not general intelligence ranking"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("models",nargs="+")
    print(json.dumps(asyncio.run(compare(p.parse_args().models)),ensure_ascii=False,indent=2))
