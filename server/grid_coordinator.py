"""Local-only integrated grid pilot. No remote transport."""
import time
from . import grid_scheduler,grid_leases,grid_worker,model_manager,monitor,fleet

async def run(job,required_gib):
    if fleet.PROVIDER!="ollama": raise RuntimeError("Local provider required")
    inv=await model_manager.inventory()
    allowed={m["name"]:m["digest"] for m in inv["models"] if not m["embedding"] and m["digest"] and m["name"] in fleet.LOCAL_MODELS.values()}
    grid_worker.validate(job,allowed)
    r=monitor.snapshot()
    gpu=r["gpu"]
    vram=max((d["free_mib"]/1024 for d in gpu["devices"]),default=0) if gpu["status"]=="ok" else 0
    now=time.time()
    node={"name":"local-pilot","kind":"compute","authenticated":True,"authorized":True,"models":allowed,"observed_at":now,"active_jobs":0,"free_ram_gib":r["ram"]["available"]/1024**3,"free_vram_gib":vram}
    choice=grid_scheduler.select(job["model"],job["digest"],[node],now,required_gib)
    if not choice["selected"]: return {"state":"unavailable","remote":False}
    token=grid_leases.reserve(job["id"],node["name"])
    if not token: return {"state":"reserved_or_interrupted","remote":False}
    result=await grid_worker.execute(job,allowed)
    if result.get("id")!=job["id"] or result.get("model")!=job["model"] or result.get("digest")!=job["digest"]: raise RuntimeError("Result identity mismatch")
    if not grid_leases.finish(job["id"],node["name"],token,result): raise RuntimeError("Expired reservation")
    return {"state":"completed","remote":False,"result":result}
