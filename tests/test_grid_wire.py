import asyncio,struct,unittest
from server import grid_wire as w
class WireTests(unittest.IsolatedAsyncioTestCase):
    async def test_frames(self):
        async def parse(raw):
            r=asyncio.StreamReader()
            r.feed_data(raw);r.feed_eof()
            return await w.read(r)
        self.assertEqual(await parse(w.encode({"text":"Bonjour"})),{"text":"Bonjour"})
        for raw in (struct.pack("!I",w.MAX_FRAME+1),struct.pack("!I",0),struct.pack("!I",13)+b'{"a":1,"a":2}'):
            with self.assertRaises(ValueError): await parse(raw)
        with self.assertRaises(ValueError): w.encode({"text":"x"*w.MAX_FRAME})
