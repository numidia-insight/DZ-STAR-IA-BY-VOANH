"""Read-only performance diagnostics; no automatic model or system changes."""
import math
import statistics
import psutil
from . import inference_gate

def summarize(rows):
    groups={}
    for row in rows:
        groups.setdefault(str(row.get("model","unknown")),[]).append(row)
    result=[]
    for model,items in sorted(groups.items()):
        rates=[r["tokens_per_second"] for r in items if type(r.get("tokens_per_second")) in (int,float) and math.isfinite(r["tokens_per_second"]) and r["tokens_per_second"]>=0]
        waits=sorted(r["wait_seconds"] for r in items if type(r.get("wait_seconds")) in (int,float) and math.isfinite(r["wait_seconds"]) and r["wait_seconds"]>=0)
        result.append({"model":model,"samples":len(items),"median_tokens_per_second":round(statistics.median(rates),2) if rates else None,"p95_wait_seconds":waits[math.ceil(.95*len(waits))-1] if waits else None})
    return result

def admission(available,total,cpu):
    if total<=0 or available<0 or available>total or not 0<=cpu<=100: raise ValueError("Invalid resource sample")
    reasons=[]
    if available<2*1024**3 or available/total<.10: reasons.append("low_available_ram")
    if cpu>=90: reasons.append("high_cpu_load")
    return {"recommendation":"defer_new_heavy_job" if reasons else "normal","reasons":reasons,"advisory_only":True}

def report():
    mem=psutil.virtual_memory()
    cpu=psutil.cpu_percent(interval=None)
    return {"models":summarize(inference_gate.metrics()),"resources":{"available_ram_bytes":mem.available,"total_ram_bytes":mem.total,"cpu_percent":cpu},"admission":admission(mem.available,mem.total,cpu),"sample_scope":"last 200 recorded inferences in this process; CPU first sample may be zero","configuration_changed":False}
