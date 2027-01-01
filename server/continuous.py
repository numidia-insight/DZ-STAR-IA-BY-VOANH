"""Opt-in in-process queue supervisor. Never starts automatically."""
import asyncio
import time
from collections import deque
from . import job_queue

class Supervisor:
    def __init__(self,journal=None):
        self.journal=journal
        self.task=None
        self.stop_event=None
        self.events=deque(maxlen=100)
    def record(self,state,ident=None):
        self.events.append({"time":time.time(),"state":state,"id":ident})
        if self.journal is not None:
            try: self.journal(state,ident)
            except Exception: self.events.append({"time":time.time(),"state":"journal_error"})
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
                    self.record(state,result.get("id"))
                delay=30 if state=="deferred" else interval
            except asyncio.CancelledError: raise
            except Exception:
                self.record("worker_error")
                delay=30
            try: await asyncio.wait_for(stop.wait(),delay)
            except TimeoutError: pass

SUPERVISOR=Supervisor(job_queue.log_event)
