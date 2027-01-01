"""Read-only Ollama inventory. No pull, delete, cloud fallback or configuration writes."""
import httpx
from . import fleet, knowledge

def summarize(tags,running,roles=None):
    roles=roles if roles is not None else fleet.LOCAL_MODELS
    models=[]
    for m in tags[:500]:
        name=m.get("name")
        if not isinstance(name,str): continue
        details=m.get("details") or {}
        models.append({"name":name,"digest":m.get("digest"),"disk_bytes":m.get("size"),"parameter_size":details.get("parameter_size"),"quantization":details.get("quantization_level"),"roles":[r for r,n in roles.items() if n==name],"embedding":name==knowledge.MODEL})
    installed={m["name"] for m in models}
    active=[{"name":m.get("name"),"loaded_bytes":m.get("size"),"vram_bytes":m.get("size_vram"),"context_length":m.get("context_length")} for m in running[:100]]
    return {"models":models,"running":active,"missing_roles":[r for r,n in roles.items() if n not in installed],"embedding_missing":knowledge.MODEL not in installed,"digest_verified":False}

async def inventory():
    if fleet.PROVIDER!="ollama": raise RuntimeError("Local provider required")
    async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=5) as client:
        tags=await client.get("http://127.0.0.1:11434/api/tags")
        tags.raise_for_status()
        running=await client.get("http://127.0.0.1:11434/api/ps")
        running.raise_for_status()
        return summarize(tags.json()["models"],running.json()["models"])
