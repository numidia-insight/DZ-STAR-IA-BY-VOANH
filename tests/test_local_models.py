import asyncio
import unittest
from unittest.mock import patch
import httpx
from server import fleet

class LocalModelsTests(unittest.TestCase):
    def test_role_validation(self):
        with self.assertRaises(ValueError):
            fleet.model_for("unknown")

    def test_local_request(self):
        async def run():
            async def handler(request):
                self.assertEqual(str(request.url), "http://127.0.0.1:11434/api/chat")
                self.assertNotIn("authorization", request.headers)
                import json
                self.assertEqual(json.loads(request.content)["model"], "review-model")
                return httpx.Response(200, json={"message":{"content":"ok"},"done_reason":"stop"})
            with patch.object(fleet, "PROVIDER", "ollama"), patch.dict(fleet.LOCAL_MODELS, {"review":"review-model"}):
                f = fleet.Flotte()
                f.charger()
                async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                    f.client = client
                    self.assertEqual(await f.call([{"role":"user","content":"test"}], role="review"), "ok")
        asyncio.run(run())
