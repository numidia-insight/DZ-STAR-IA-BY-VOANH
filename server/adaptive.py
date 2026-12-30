"""Advisory ranking only; never changes model configuration."""
import math
from .model_compare import GROUPS

def recommend(report,installed,category,policy="accuracy"):
    if category not in set(GROUPS.values()) or policy not in {"accuracy","speed"}:
        raise ValueError("Invalid recommendation policy")
    expected=sum(g==category for g in GROUPS.values())
    candidates=[]
    for model in report["results"]:
        name=model["model"]
        digest=model["digest"]
        if not digest or installed.get(name)!=digest: continue
        rows=[r for r in model["cases"] if GROUPS.get(r["case"])==category]
        if len(rows)!=expected or len({r["case"] for r in rows})!=expected: continue
        if any("error" in r or type(r["passed"]) is not bool for r in rows): continue
        if any(not isinstance(r["seconds"],(float,int)) or not math.isfinite(r["seconds"]) or r["seconds"]<0 for r in rows): continue
        passed=sum(r["passed"] for r in rows)
        if passed/expected<0.8: continue
        candidates.append({"model":name,"digest":digest,"passed":passed,"total":expected,"mean_seconds":sum(r["seconds"] for r in rows)/expected})
    if policy=="accuracy":
        candidates.sort(key=lambda r:(-r["passed"],r["mean_seconds"],r["model"]))
    else:
        candidates.sort(key=lambda r:(r["mean_seconds"],-r["passed"],r["model"]))
    return {"category":category,"policy":policy,"recommended":candidates[0] if candidates else None,"candidates":candidates,"configuration_changed":False,"review_required":True,"scope":"elementary benchmark only"}
