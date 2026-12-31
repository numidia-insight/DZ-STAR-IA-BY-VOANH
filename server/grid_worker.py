"""Local worker core. No remote listener, shell, tools or cloud fallback."""
import asyncio
import re
from . import fleet,model_manager,inference_gate
import httpx

def validate(job,allowed):
    if not isinstance(job,dict) or set(job)!={"id","kind","model","digest","prompt","max_tokens"}: raise ValueError("Invalid job fields")
    if not isinstance(job["id"],str) or not re.fullmatch(r"[a-f0-9]{32}",job["id"]): raise ValueError("Invalid job ID")
    if job["kind"]!="text": raise ValueError("Unsupported job")
    if not isinstance(job["model"],str) or not isinstance(job["digest"],str) or allowed.get(job["model"])!=job["digest"] or not job["digest"]: raise ValueError("Model not authorized")
    if not isinstance(job["prompt"],str) or not 1<=len(job["prompt"])<=16000: raise ValueError("Invalid prompt")
    if type(job["max_tokens"]) is not int or not 1<=job["max_tokens"]<=2048: raise ValueError("Invalid token limit")

async def execute(job,allowed):
    if fleet.PROVIDER!="ollama": raise RuntimeError("Local provider required")
    validate(job,allowed)
    async with asyncio.timeout(180):
        async with inference_gate.gate():
            inventory=await model_manager.inventory()
            if not any(m["name"]==job["model"] and m["digest"]==job["digest"] and not m["embedding"] for m in inventory["models"]): raise ValueError("Installed model changed")
            async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=120) as client:
                response=await client.post("http://127.0.0.1:11434/api/chat",json={"model":job["model"],"messages":[{"role":"user","content":job["prompt"]}],"stream":False,"options":{"num_predict":job["max_tokens"],"num_ctx":8192}})
                response.raise_for_status()
                result=response.json()["message"]["content"]
                if not isinstance(result,str) or not 1<=len(result)<=100000: raise ValueError("Invalid output")
    return {"id":job["id"],"text":result,"model":job["model"],"digest":job["digest"],"verified":False}
