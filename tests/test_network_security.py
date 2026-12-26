import asyncio
import unittest
from unittest.mock import patch, AsyncMock
import httpx
from server.medias import _public_get
from server import fleet

@patch.object(fleet, "WEB_RESEARCH", True)
class NetworkTests(unittest.TestCase):
    def test_pinned_host_and_sni(self):
        async def run():
            async def handler(request):
                self.assertEqual(request.url.host, "93.184.216.34")
                self.assertEqual(request.headers["host"], "example.com")
                self.assertEqual(request.extensions["sni_hostname"], "example.com")
                return httpx.Response(200, content=b"ok")
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                with patch.object(asyncio.get_running_loop(), "getaddrinfo", new=AsyncMock(return_value=[(2,1,6,"",("93.184.216.34",443))])):
                    result = await _public_get(client, "https://example.com/")
                    self.assertEqual(result.content, b"ok")
        asyncio.run(run())

    def test_large_document_rejected(self):
        async def run():
            async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=b"x" * (5*1024*1024+1)))) as client:
                with patch.object(asyncio.get_running_loop(), "getaddrinfo", new=AsyncMock(return_value=[(2,1,6,"",("93.184.216.34",443))])):
                    with self.assertRaises(ValueError):
                        await _public_get(client, "https://example.com/")
        asyncio.run(run())

class OfflineTests(unittest.TestCase):
    def test_offline_before_dns(self):
        async def run():
            with patch.object(fleet,"WEB_RESEARCH",False), patch.object(asyncio.get_running_loop(),"getaddrinfo",new=AsyncMock()) as dns:
                with self.assertRaises(ValueError):
                    await _public_get(AsyncMock(),"https://example.com")
                dns.assert_not_called()
        asyncio.run(run())
