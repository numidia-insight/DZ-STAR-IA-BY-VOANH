"""One mission per mutually authenticated stream. No listener or discovery."""
import asyncio
from . import secure_link,grid_wire,grid_worker

def authenticate(writer,pin):
    tls=writer.get_extra_info("ssl_object")
    if tls is None: raise ValueError("TLS required")
    secure_link.verify_peer(tls,pin)

async def serve(reader,writer,pin,allowed,authorized,execute=None):
    try:
        authenticate(writer,pin)
        if not authorized(): raise ValueError("Peer revoked")
        job=await grid_wire.read(reader)
        grid_worker.validate(job,allowed)
        if not authorized(): raise ValueError("Peer revoked")
        result=await asyncio.wait_for((execute or grid_worker.execute)(job,allowed),180)
        if not authorized(): raise ValueError("Peer revoked")
        await grid_wire.write(writer,result)
    finally:
        writer.close()
        try: await asyncio.wait_for(writer.wait_closed(),5)
        except (OSError,TimeoutError): pass

async def request(reader,writer,pin,job,allowed):
    try:
        authenticate(writer,pin)
        grid_worker.validate(job,allowed)
        await grid_wire.write(writer,job)
        async with asyncio.timeout(200):
            result=await grid_wire.read(reader,timeout=195)
        if any(result.get(k)!=job[k] for k in ("id","model","digest")): raise ValueError("Result identity mismatch")
        if not isinstance(result.get("text"),str) or not 1<=len(result["text"])<=100000: raise ValueError("Invalid result")
        return {"id":job["id"],"model":job["model"],"digest":job["digest"],"text":result["text"],"verified":False}
    finally:
        writer.close()
        try: await asyncio.wait_for(writer.wait_closed(),5)
        except (OSError,TimeoutError): pass
