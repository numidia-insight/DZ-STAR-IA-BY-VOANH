import unittest,ssl
from server.grid_service import WorkerService
class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_lifecycle(self):
        s=WorkerService()
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        with self.assertRaises(ValueError): await s.start(ctx,"pin",{},lambda:True)
        ctx.minimum_version=ssl.TLSVersion.TLSv1_3
        ctx.verify_mode=ssl.CERT_REQUIRED
        with self.assertRaises(ValueError): await s.start(ctx,"pin",{},lambda:False)
        try:
            status=await s.start(ctx,"pin",{},lambda:True)
            self.assertTrue(status["running"])
            self.assertFalse(status["lan_enabled"])
            self.assertGreater(status["port"],0)
            with self.assertRaises(RuntimeError): await s.start(ctx,"pin",{},lambda:True)
        finally:
            await s.stop()
        self.assertFalse(s.status()["running"])
