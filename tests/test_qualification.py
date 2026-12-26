import asyncio
import unittest
from unittest.mock import patch,AsyncMock
from server import qualification

class QualificationTests(unittest.TestCase):
    def test_missing_models(self):
        report={"provider":"ollama","web_research":False,"ollama_reachable":True,"missing_models":["missing"]}
        with patch.object(qualification.doctor,"diagnose",AsyncMock(return_value=report)),patch.object(qualification.httpx,"AsyncClient") as client:
            result=asyncio.run(qualification.qualify())
            self.assertFalse(result["passed"])
            self.assertFalse(result["network_isolation_proven"])
            client.assert_not_called()
