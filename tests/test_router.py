import unittest
from server.router import choose

class RouterTests(unittest.TestCase):
    def test_roles(self):
        for prompt,role in [("Écris un script Python","coding"),("Vérifier la conformité","review"),("Comparer les scénarios","reasoning"),("Rédiger un courriel","writing"),("Bonjour","general")]:
            self.assertEqual(choose(prompt)["role"],role)
    def test_manual(self):
        self.assertEqual(choose("Python","writing")["method"],"manual")
        self.assertEqual(choose("Python","writing")["role"],"writing")
        with self.assertRaises(ValueError): choose("Python","unknown")
