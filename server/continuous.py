"""Opt-in in-process queue supervisor. Never starts automatically."""
import asyncio
import time
from collections import deque

class Supervisor:
    def __init__(self):
        self.task=None
        self.stop_event=None
        self.events=deque(maxlen=100)
    def status(self):
        return {"active":self.task is not None and not self.task.done(),"stopping":bool(self.stop_event and self.stop_event.is_set()),"events":list(self.events)}
    def start(self,run,interval=5):
        if self.task is not None and not self.task.done(): return False
        if not 1<=interval<=60: raise ValueError("Invalid interval")
        self.stop_event=asyncio.Event()
        self.task=asyncio.create_task(self.loop(run,interval,self.stop_event))
        return True
    def stop(self):
        if self.stop_event is not None: self.stop_event.set()
    async def loop(self,run,interval,stop):
        while not stop.is_set():
            try:
                result=await run()
                state=result.get("state","unknown")
                if state not in {"idle","busy"}:
                    self.events.append({"time":time.time(),"state":state,"id":result.get("id")})
                delay=30 if state=="deferred" else interval
            except asyncio.CancelledError: raise
            except Exception:
                self.events.append({"time":time.time(),"state":"worker_error"})
                delay=30
            try: await asyncio.wait_for(stop.wait(),delay)
            except TimeoutError: pass

SUPERVISOR=Supervisor()
