import asyncio,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,AsyncMock
from server import grid_ca,node_identity,secure_link,grid_service,grid_session

class EndToEnd(unittest.IsolatedAsyncioTestCase):
    async def test_exchange(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);pw=b"test-password-123456"
            grid_ca.create(root/"ca",pw)
            pins={}
            for name in ("worker","coordinator"):
                p=root/name
                pins[name]=node_identity.create(p,name,pw)["fingerprint"]
                (p/"node.pem").write_bytes(grid_ca.issue(root/"ca",pw,(p/"node.csr").read_bytes(),name,pins[name],confirmed=True))
            def ctx(name,server=False):
                p=root/name
                return secure_link.context(root/"ca"/"ca.pem",p/"node.pem",p/"node.key",server=server,password=pw)
            job={"id":"a"*32,"kind":"text","model":"m","digest":"d","prompt":"Bonjour","max_tokens":32}
            result={"id":job["id"],"model":"m","digest":"d","text":"Bonjour","verified":False}
            service=grid_service.WorkerService()
            with patch("server.grid_worker.execute",new=AsyncMock(return_value=result)) as worker:
                try:
                    status=await service.start(ctx("worker",True),pins["coordinator"],{"m":"d"},lambda:True)
                    reader,writer=await asyncio.open_connection("127.0.0.1",status["port"],ssl=ctx("coordinator"),server_hostname="worker")
                    self.assertEqual(await grid_session.request(reader,writer,pins["worker"],job,{"m":"d"}),result)
                    worker.assert_awaited_once()
                finally:
                    await service.stop()
            self.assertFalse(service.status()["running"])
