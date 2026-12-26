import asyncio
import unittest
from unittest.mock import AsyncMock
from server import fleet, medias

class SecurityTests(unittest.TestCase):
    def test_budget(self):
        f = fleet.Flotte()
        f.request_limit = 1
        f._reserve_request()
        with self.assertRaises(RuntimeError):
            f._reserve_request()

    def test_no_implicit_key_files(self):
        self.assertEqual(fleet.Flotte().chemins_cles(), [])

    def test_private_destination(self):
        client = AsyncMock()
        with self.assertRaises(ValueError):
            asyncio.run(medias._public_get(client, "http://127.0.0.1/"))
        client.get.assert_not_called()

    def test_invalid_scheme(self):
        with self.assertRaises(ValueError):
            asyncio.run(medias._public_get(AsyncMock(), "file:///etc/passwd"))
