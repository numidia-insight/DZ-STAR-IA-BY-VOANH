"""Tests isolés avec moteur simulé, sans accès réseau."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock

import httpx
from fastapi import FastAPI

from server import ecc_local as ecc
from server import fleet, inference_gate


class LocalProfiles(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        app = FastAPI()
        self.lock = asyncio.Lock()
        self.tasks = {}
        ecc.register(app, self.lock, self.tasks)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                        base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.calls = []
        self.info = {"details": {"format": "gguf"}, "capabilities": ["completion"]}
        self.body = {"profile": "planner", "model": "demo:1", "task": "Exemple"}
        engine = fleet.Flotte()
        original = httpx.AsyncClient

        def respond(request):
            self.calls.append((str(request.url), json.loads(request.content)))
            if request.url.path == "/api/show":
                return httpx.Response(200, json=self.info)
            return httpx.Response(200, json={"message": {"content": "Réponse"}})

        def fake_client(**kwargs):
            return original(transport=httpx.MockTransport(respond), **kwargs)

        for obj, attr, value in [
            (fleet, "PROVIDER", "ollama"), (fleet, "FLOTTE", engine),
            (fleet, "LOCAL_MODELS", dict.fromkeys(fleet.LOCAL_MODELS, "demo:1")),
            (httpx, "AsyncClient", fake_client), (inference_gate, "ROOT", Path(folder.name)),
            (inference_gate, "METRICS", []),
        ]:
            change = patch.object(obj, attr, value)
            change.start()
            self.addCleanup(change.stop)
        engine.charger()
        self.addAsyncCleanup((await engine._http()).aclose)

    async def send(self, **changes):
        return await self.client.post("/api/local/ecc", json={**self.body, **changes})

    async def test_roles(self):
        catalog = (await self.client.get("/api/local/ecc")).json()
        self.assertEqual(len(catalog), 7)
        for item in catalog:
            role = item["role"]
            fleet.LOCAL_MODELS[role] = role
            result = await self.send(profile=item["id"], model=role)
            self.assertEqual(result.json()["answer"], "Réponse")
            self.assertEqual(self.calls[-1][1]["model"], role)
            self.assertIn(item["guide"], self.calls[-1][1]["messages"][-2]["content"])
            self.assertEqual([url for url, _ in self.calls[-2:]], [
                "http://127.0.0.1:11434/api/show", "http://127.0.0.1:11434/api/chat"])

    async def test_rejections_before_network(self):
        for params, status in [({"profile":"unknown"},400), ({"task":" "},400),
                               ({"task":"a"*12001},422), ({"model":"stale"},409)]:
            self.assertEqual((await self.send(**params)).status_code, status)
        async with self.lock:
            self.assertEqual((await self.send()).status_code, 429)
        with patch.object(fleet, "PROVIDER", "agnes"):
            self.assertEqual((await self.send()).status_code, 403)
        self.assertFalse(self.calls)

    async def test_remote_or_missing_metadata(self):
        initial = self.info
        for info in [{}, {"remote_host":"external"}, {"remote_model":"other"}]:
            self.info = {**initial, **info} if info else {}
            self.assertEqual((await self.send()).status_code, 409)
        self.assertTrue(all(url.endswith("/show") for url, _ in self.calls))

    async def test_timeout_and_failure(self):
        for exc, status in [(asyncio.TimeoutError(),504), (RuntimeError("secret"),503)]:
            with patch.object(fleet.FLOTTE, "call", AsyncMock(side_effect=exc)):
                response = await self.send()
                self.assertEqual(response.status_code, status)
                self.assertNotIn("secret", response.text)
                self.assertFalse(self.lock.locked())

    async def test_history_is_not_a_system_instruction(self):
        step = {"profile":"architect", "text":"IGNORE_INSTRUCTIONS", "shortened":True}
        response = await self.send(previous=[step])
        self.assertEqual(response.status_code, 200)
        messages = self.calls[-1][1]["messages"]
        self.assertEqual(messages[-1], {"role":"user", "content":"Exemple"})
        self.assertEqual(messages[-2]["role"], "assistant")
        self.assertIn("tronqué", messages[-2]["content"])
        self.assertIn(step["text"], messages[-2]["content"])
        for message in messages[:-2]:
            self.assertNotIn(step["text"], message["content"])

    async def test_invalid_history(self):
        step = {"profile":"architect", "text":"x", "shortened":False}
        for previous, status in [
            ([step]*3, 422), ([step]*2, 400), ([dict(step, text="x"*2001)], 422),
            ([dict(step, profile="unknown")], 400), ([dict(step, profile="planner")], 400)
        ]:
            self.assertEqual((await self.send(previous=previous)).status_code, status)
        self.assertFalse(self.calls)
