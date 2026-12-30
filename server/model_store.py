"""Explicit network-enabled model installation; inference remains local."""
import asyncio
import json
import os
import shutil
from pathlib import Path
import httpx
from . import fleet

CATALOG={
    "qwen3:4b":{"role":"general","estimated_gb":4},
    "qwen3:8b":{"role":"general","estimated_gb":7},
    "deepseek-r1:8b":{"role":"reasoning","estimated_gb":7},
    "qwen2.5-coder:7b":{"role":"coding","estimated_gb":7},
    "mistral:7b":{"role":"writing","estimated_gb":7},
}
def enabled():
    return fleet.PROVIDER=="ollama" and os.environ.get("DZ_STAR_ALLOW_MODEL_DOWNLOAD","1")=="1"

def validate(name,confirmed=False):
    if name not in CATALOG: raise ValueError("Model not in catalog")
    if not confirmed or not enabled(): raise PermissionError("Model downloads disabled")
    root=Path(os.environ.get("OLLAMA_MODELS",str(Path.home()/".ollama"/"models")))
    while not root.exists():
        if root==root.parent: raise ValueError("Model storage unavailable")
        root=root.parent
    if shutil.disk_usage(root).free < (CATALOG[name]["estimated_gb"]+5)*10**9:
        raise ValueError("Insufficient estimated disk space")

async def pull(name,progress,confirmed=False):
    validate(name,confirmed)
    async with asyncio.timeout(3600):
        async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=120) as client:
            async with client.stream("POST","http://127.0.0.1:11434/api/pull",json={"model":name,"stream":True}) as r:
                r.raise_for_status()
                async for line in r.aiter_lines():
                    if len(line)>65536: raise ValueError("Invalid progress")
                    data=json.loads(line)
                    if data.get("error"): raise RuntimeError("Ollama download failed")
                    progress({"status":str(data.get("status",""))[:200],"total":data.get("total"),"completed":data.get("completed")})
                    if data.get("status")=="success": return
    raise RuntimeError("Download not confirmed")
