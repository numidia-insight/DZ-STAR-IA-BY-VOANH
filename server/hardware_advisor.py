"""Advisory estimates, not measured inference requirements."""
from . import monitor,model_store
GIB=1024**3

def assess(resources,catalog=None):
    catalog=model_store.CATALOG if catalog is None else catalog
    ram=resources["ram"]["available"]/GIB
    disk=resources["disk"]["free"]/10**9
    gpu=resources["gpu"]
    vram=max((d["free_mib"]/1024 for d in gpu["devices"]),default=0) if gpu["status"]=="ok" else None
    rows=[]
    for name,m in catalog.items():
        # Conservative planning envelope; context and quantization change actual use.
        working=m["estimated_gb"]+3
        if disk<m["estimated_gb"]+5: state="disk_low"
        elif ram<2: state="memory_low"
        elif vram is not None and vram>=working: state="gpu_candidate"
        elif ram>=working+2: state="cpu_candidate"
        else: state="memory_uncertain"
        rows.append({"model":name,"role":m["role"],"state":state,"working_gib_estimate":working,"disk_gb_estimate":m["estimated_gb"]+5})
    return {"models":rows,"available_ram_gib":round(ram,2),"free_vram_gib":vram,"home_disk_free_gb":round(disk,2),"gpu_status":gpu["status"],"advisory_only":True,"disk_scope":"home volume; actual model storage checked separately"}

def report():
    return assess(monitor.snapshot())
