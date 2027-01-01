import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from server import main, office, learning, fleet

class APIIntegration(unittest.TestCase):
    def test_local_routes(self):
        async def run():
            transport=httpx.ASGITransport(app=main.app,client=("127.0.0.1",12345))
            async with httpx.AsyncClient(transport=transport,base_url="http://127.0.0.1:7891") as c:
                self.assertEqual((await c.get("/control")).status_code,401)
                auth=("admin","integration-test-password")
                self.assertEqual((await c.get("/control",auth=auth,headers={"Origin":"https://example.com"})).status_code,403)
                self.assertEqual((await c.get("/control",auth=auth,headers={"Host":"example.com"})).status_code,403)
                r=await c.get("/control",auth=auth)
                self.assertEqual(r.status_code,200)
                self.assertEqual(r.headers["cache-control"],"no-store")
                r=await c.post("/api/local/office",auth=auth,json={"format":"docx","title":"Test","sections":[{"heading":"A","body":"B"}]})
                self.assertEqual(r.status_code,200,r.text)
                download=await c.get("/api/local/office/"+r.json()["id"],auth=auth)
                self.assertEqual(download.status_code,200)
                self.assertTrue(download.content.startswith(b"PK"))
                r=await c.post("/api/local/analytics",auth=auth,json={"csv":"a,b\n1,2\n3,4","delimiter":","})
                self.assertEqual(r.status_code,200,r.text)
                r=await c.post("/api/local/learning/test",auth=auth,json={"prompt":"Question","correction":"Answer"})
                self.assertEqual(r.status_code,200,r.text)
                i=r.json()["id"]
                self.assertEqual((await c.post(f"/api/local/learning/test/{i}/review",auth=auth,json={"status":"accepted"})).status_code,200)
                self.assertEqual((await c.get("/api/local/learning/other",auth=auth)).json()["examples"],[])
                self.assertEqual((await c.get("/api/local/performance",auth=auth)).status_code,200)
        with tempfile.TemporaryDirectory() as d, patch.dict("os.environ",{"DZ_STAR_PASSWORD":"integration-test-password"}), patch.object(office,"ROOT",Path(d)/"office"), patch.object(learning,"ROOT",Path(d)/"learning"):
            asyncio.run(run())
