import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import evaluation

class EvaluationTests(unittest.TestCase):
    def test_exact(self):
        self.assertTrue(evaluation.score(" 703 ","703"))
        self.assertFalse(evaluation.score("703 or 704","703"))
    def test_benchmark(self):
        with tempfile.TemporaryDirectory() as d, patch.object(evaluation,"ROOT",Path(d)), patch.object(evaluation.fleet,"PROVIDER","ollama"):
            answers=iter(c[2] for c in evaluation.CASES)
            async def fake(messages,**kw): return next(answers)
            result=asyncio.run(evaluation.benchmark("general",fake))
            self.assertEqual(result["passed"],len(evaluation.CASES))
            self.assertEqual(result["total"],len(evaluation.CASES))
            self.assertEqual(evaluation.history()[0],result)
            self.assertGreater(evaluation.feedback("question","wrong","correct"),0)
