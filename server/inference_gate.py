"""Cooperative cross-process inference lock on Windows and POSIX."""
import asyncio
import time
import os
from pathlib import Path
from contextlib import asynccontextmanager
from collections import deque

ROOT=Path.home()/"STARTRECK"/"runtime"
METRICS=deque(maxlen=200)

def try_lock(f):
    f.seek(0)
    try:
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        return True
    except OSError:
        return False

@asynccontextmanager
async def gate(timeout=120):
    ROOT.mkdir(parents=True,exist_ok=True)
    with (ROOT/"inference.lock").open("a+b") as f:
        if f.tell()==0:
            f.write(b"0");f.flush()
        start=time.monotonic()
        while not try_lock(f):
            if time.monotonic()-start>=timeout: raise TimeoutError("Local inference busy")
            await asyncio.sleep(.2)
        try:
            yield time.monotonic()-start
        finally:
            f.seek(0)
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_UN)

def record(model,data,wait):
    count=data.get("eval_count")
    duration=data.get("eval_duration")
    rate=count*1e9/duration if isinstance(count,int) and count>=0 and isinstance(duration,int) and duration>0 else None
    METRICS.append({"model":model,"tokens":count if isinstance(count,int) else None,"tokens_per_second":rate,"wait_seconds":round(wait,3)})

def metrics():
    return list(METRICS)
