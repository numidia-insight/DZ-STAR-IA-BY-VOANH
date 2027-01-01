import unittest,tempfile
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives.serialization import load_pem_private_key,Encoding,PublicFormat
from server.node_identity import create
class IdentityTests(unittest.TestCase):
    def test_create(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"node"
            password=b"test-password-123456"
            info=create(p,"worker-01",password)
            raw=(p/"node.key").read_bytes()
            self.assertIn(b"ENCRYPTED PRIVATE KEY",raw)
            key=load_pem_private_key(raw,password)
            csr=x509.load_pem_x509_csr((p/"node.csr").read_bytes())
            self.assertTrue(csr.is_signature_valid)
            self.assertEqual(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),info["public_key"])
            self.assertEqual(csr.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),info["public_key"])
            with self.assertRaises(FileExistsError): create(p,"worker-01",password)
            with self.assertRaises(ValueError): create(Path(d)/"bad","../bad",password)
