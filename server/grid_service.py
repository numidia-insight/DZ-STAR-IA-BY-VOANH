"""Explicitly started loopback-only worker. No LAN exposure."""
import asyncio
import ssl
from . import grid_session

class WorkerService:
    def __init__(self):
        self.server=None
        self.active=set()
        self.stopping=False

    async def start(self,context,pin,allowed,authorized,port=0):
        if self.server is not None or self.stopping: raise RuntimeError("Already started or stopping")
        if not isinstance(context,ssl.SSLContext) or context.verify_mode!=ssl.CERT_REQUIRED or context.minimum_version<ssl.TLSVersion.TLSv1_3:
            raise ValueError("Mutual TLS 1.3 required")
        if not callable(authorized) or not authorized(): raise ValueError("Peer not authorized")
        async def handle(reader,writer):
            if self.stopping or self.active:
                writer.close()
                return
            task=asyncio.current_task()
            self.active.add(task)
            try:
                await grid_session.serve(reader,writer,pin,dict(allowed),authorized)
            except Exception:
                writer.close()
            finally:
                self.active.discard(task)
        self.server=await asyncio.start_server(handle,"127.0.0.1",port,ssl=context,ssl_handshake_timeout=5,ssl_shutdown_timeout=5,backlog=4)
        return self.status()

    def status(self):
        return {"running":self.server is not None,"active":len(self.active),"address":"127.0.0.1","port":self.server.sockets[0].getsockname()[1] if self.server and self.server.sockets else None,"lan_enabled":False}

    async def stop(self):
        self.stopping=True
        try:
            if self.server:
                self.server.close()
                await self.server.wait_closed()
                self.server=None
            if self.active:
                await asyncio.gather(*tuple(self.active),return_exceptions=True)
        finally:
            self.stopping=False
