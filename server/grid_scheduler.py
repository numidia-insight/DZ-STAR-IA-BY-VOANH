"""Pure scheduling policy. Inputs must come from authenticated transport, not UI claims."""
import math

def select(model,digest,nodes,now,required_gib):
    if not isinstance(model,str) or not model or not isinstance(digest,str) or not digest: raise ValueError("Model identity required")
    if not math.isfinite(required_gib) or not 1<=required_gib<=512: raise ValueError("Invalid memory estimate")
    if not math.isfinite(now): raise ValueError("Invalid time")
    candidates=[]
    for n in nodes:
        if n.get("kind")!="compute" or n.get("authenticated") is not True or n.get("authorized") is not True: continue
        if n.get("models",{}).get(model)!=digest: continue
        age=now-n["observed_at"]
        if not math.isfinite(age) or not 0<=age<=30: continue
        if type(n.get("active_jobs")) is not int or n["active_jobs"]!=0: continue
        ram=n["free_ram_gib"]
        vram=n["free_vram_gib"]
        if not all(math.isfinite(x) and x>=0 for x in (ram,vram)): continue
        if ram<2: continue
        if vram>=required_gib: mode="gpu"
        elif ram>=required_gib+2: mode="cpu"
        else: continue
        candidates.append({"node":n["name"],"mode":mode,"headroom_gib":round((vram if mode=="gpu" else ram)-required_gib,2)})
    candidates.sort(key=lambda x:(x["mode"]!="gpu",-x["headroom_gib"],x["node"]))
    return {"selected":candidates[0] if candidates else None,"candidates":candidates,"dispatched":False}
