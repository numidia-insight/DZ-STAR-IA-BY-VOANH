import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import learning

class LearningTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d, patch.object(learning,"ROOT",Path(d)):
            i=learning.propose("project_a","Calculate annual revenue","Use net revenue")
            self.assertEqual(learning.relevant("project_a","Calculate annual revenue"),[])
            self.assertFalse(learning.review("project_b",i,"accepted"))
            self.assertTrue(learning.review("project_a",i,"accepted"))
            self.assertEqual(learning.relevant("project_a","Calculate annual revenue")[0]["id"],i)
            self.assertEqual(learning.relevant("project_b","Calculate annual revenue"),[])
            learning.review("project_a",i,"revoked")
            self.assertEqual(learning.relevant("project_a","Calculate annual revenue"),[])
