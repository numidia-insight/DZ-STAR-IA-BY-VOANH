"""Operator-run local smoke test; no downloads or persistent document writes."""
import asyncio
import json
import math
import time
import httpx
from . import fleet, knowledge, doctor, inference_gate

async def qualify():
    report=await doctor.diagnose()
    checks={"local_provider":report["provider"]=="ollama","web_disabled":not report["web_research"],"ollama_reachable":report["ollama_reachable"],"models_present":not report["missing_models"]}
    results=[]
    if all(checks.values()):
        async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=120) as client:
            for model in sorted(set(fleet.LOCAL_MODELS.values())):
                start=time.monotonic()
                try:
                    async with inference_gate.gate():
                        r=await client.post("http://127.0.0.1:11434/api/chat",json={"model":model,"messages":[{"role":"user","content":"Return only the integer 42."}],"stream":False,"options":{"temperature":0,"num_predict":256}})
                        r.raise_for_status()
                        data=r.json()
                    passed=data["message"]["content"].strip()=="42"
                except (httpx.HTTPError,ValueError,KeyError,TypeError,TimeoutError):
                    passed=False
                results.append({"model":model,"passed":passed,"seconds":round(time.monotonic()-start,3)})
        try:
            vectors=await knowledge.embed(["NUMIDIA qualification","test local"])
            checks["embedding"]=len(vectors)==2 and len(vectors[0])==len(vectors[1]) and all(v and all(math.isfinite(x) for x in v) for v in vectors)
        except (httpx.HTTPError,ValueError,KeyError,TypeError,TimeoutError):
            checks["embedding"]=False
        checks["inference"]=bool(results) and all(r["passed"] for r in results)
    else:
        checks.update(embedding=False,inference=False)
    return {"checks":checks,"models":results,"passed":all(checks.values()),"network_isolation_proven":False,"production_approved":False}

if __name__=="__main__":
    report=asyncio.run(qualify())
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(0 if report["passed"] else 1)
