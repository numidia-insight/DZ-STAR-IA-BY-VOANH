"""Read-only preflight; never downloads models or changes configuration."""
import asyncio
import json
import os
import sys
import httpx
from . import fleet, knowledge, monitor

async def diagnose():
    report={"python":sys.version.split()[0],"provider":fleet.PROVIDER,"web_research":fleet.WEB_RESEARCH,"resources":await asyncio.to_thread(monitor.snapshot),"password_configured":len(os.environ.get("DZ_STAR_PASSWORD",""))>=16}
    required=set(fleet.LOCAL_MODELS.values())|{knowledge.MODEL}
    report["required_models"]=sorted(required)
    report["ollama_reachable"]=False
    report["missing_models"]=sorted(required)
    try:
        async with httpx.AsyncClient(trust_env=False,timeout=5,follow_redirects=False) as client:
            r=await client.get("http://127.0.0.1:11434/api/tags")
            r.raise_for_status()
            names={m["name"] for m in r.json()["models"]}
        report["ollama_reachable"]=True
        report["installed_models"]=sorted(names)
        report["missing_models"]=sorted(required-names)
    except (httpx.HTTPError,ValueError,KeyError,TypeError):
        pass
    report["local_ready"]=report["provider"]=="ollama" and report["ollama_reachable"] and not report["missing_models"] and report["password_configured"]
    return report

if __name__=="__main__":
    print(json.dumps(asyncio.run(diagnose()),ensure_ascii=False,indent=2))
