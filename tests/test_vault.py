import tempfile
import unittest
from pathlib import Path
from cryptography.exceptions import InvalidTag
from server import vault

class VaultTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            a,b,c=[Path(d)/n for n in ("a","b","c")]
            a.write_bytes(b"private data")
            password="long test password only"
            vault.encrypt(a,b,password)
            self.assertNotIn(b"private data",b.read_bytes())
            with self.assertRaises(InvalidTag): vault.decrypt(b,c,"incorrect test password")
            self.assertFalse(c.exists())
            vault.decrypt(b,c,password)
            self.assertEqual(a.read_bytes(),c.read_bytes())
            with self.assertRaises(FileExistsError): vault.decrypt(b,c,password)
            raw=bytearray(b.read_bytes())
            raw[-1]^=1
            b.write_bytes(raw)
            with self.assertRaises(InvalidTag): vault.decrypt(b,Path(d)/"tampered",password)
