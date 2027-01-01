import asyncio
import unittest
from server.continuous import Supervisor

class SupervisorTests(unittest.IsolatedAsyncioTestCase):
    async def test_lifecycle(self):
        s=Supervisor()
        entered=asyncio.Event()
        release=asyncio.Event()
        async def run():
            entered.set()
            await release.wait()
            return {"state":"completed","id":"example"}
        self.assertFalse(s.status()["active"])
        self.assertTrue(s.start(run,1))
        await asyncio.wait_for(entered.wait(),2)
        self.assertFalse(s.start(run,1))
        s.stop()
        self.assertTrue(s.status()["active"])
        release.set()
        await asyncio.wait_for(s.task,2)
        self.assertFalse(s.status()["active"])
        self.assertEqual(s.status()["events"][-1]["state"],"completed")
