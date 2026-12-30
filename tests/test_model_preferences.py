import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import model_preferences as p,fleet

class PreferencesTests(unittest.TestCase):
    def test_restore(self):
        with tempfile.TemporaryDirectory() as d,patch.object(p,"DB",Path(d)/"prefs.sqlite"),patch.dict(fleet.LOCAL_MODELS,{"coding":"default"}):
            p.save("coding","local-code","digest")
            self.assertEqual(p.restore({"models":[]})["skipped"],["coding"])
            self.assertEqual(fleet.LOCAL_MODELS["coding"],"default")
            p.restore({"models":[{"name":"local-code","digest":"changed","embedding":False}]})
            self.assertEqual(fleet.LOCAL_MODELS["coding"],"default")
            p.restore({"models":[{"name":"local-code","digest":"digest","embedding":False}]})
            self.assertEqual(fleet.LOCAL_MODELS["coding"],"local-code")
