import asyncio,unittest
from unittest.mock import patch,AsyncMock
from server import grid_session as s,grid_wire
class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_session(self):
        job={"id":"a"*32,"kind":"text","model":"m","digest":"d","prompt":"Bonjour","max_tokens":32}
        result={"id":job["id"],"model":"m","digest":"d","text":"Bonjour","verified":False}
        class Writer:
            def __init__(self): self.data=b"";self.closed=False
            def write(self,data): self.data+=data
            async def drain(self): pass
            def close(self): self.closed=True
            async def wait_closed(self): pass
        def reader(data):
            r=asyncio.StreamReader();r.feed_data(grid_wire.encode(data));r.feed_eof();return r
        worker=AsyncMock(return_value=result)
        with patch.object(s,"authenticate"):
            w=Writer()
            await s.serve(reader(job),w,"pin",{"m":"d"},lambda:True,worker)
            self.assertTrue(w.closed)
            r=asyncio.StreamReader();r.feed_data(w.data);r.feed_eof()
            self.assertEqual(await grid_wire.read(r),result)
            self.assertEqual(await s.request(reader(result),Writer(),"pin",job,{"m":"d"}),result)
            with self.assertRaises(ValueError):
                await s.serve(reader(job),Writer(),"pin",{"m":"d"},lambda:False,worker)
            self.assertEqual(worker.await_count,1)
