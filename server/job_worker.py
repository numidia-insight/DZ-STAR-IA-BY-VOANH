"""Execute one explicitly queued local job; no external actions."""
import asyncio
from . import job_queue,performance,fleet,fact_check,editorial

async def run_one():
    if fleet.PROVIDER!="ollama": raise RuntimeError("Local provider required")
    if performance.report()["admission"]["recommendation"]!="normal":
        return {"state":"deferred","reason":"resource_pressure"}
    job=job_queue.claim()
    if job is None: return {"state":"idle"}
    ident=job["id"]
    try:
        p=job["payload"]
        if job["kind"]=="fact_check":
            result=await asyncio.wait_for(fact_check.assess(p["claim"],workspace=p.get("workspace","default")),480)
        elif job["kind"]=="editorial":
            result=await asyncio.wait_for(editorial.draft(p["srt"],p.get("format","article"),p.get("language","fr")),330)
        else: raise ValueError("Unsupported job")
        job_queue.finish(ident,result)
        return {"state":"completed","id":ident}
    except asyncio.CancelledError:
        # Leave running state for explicit stopped-worker recovery.
        raise
    except Exception:
        job_queue.finish(ident,{"error":"local_job_failed"},failed=True)
        return {"state":"failed","id":ident}
