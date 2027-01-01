import hashlib
import tempfile
import unittest
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization as s
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from tools import release_signature as r

class SignatureTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); archive=root/"archive.zip";archive.write_bytes(b"candidate")
            key=Ed25519PrivateKey.generate();pub=key.public_key()
            private=root/"private.pem";public=root/"public.pem";sig=root/"signature"
            password=b"test-only-password"
            private.write_bytes(key.private_bytes(s.Encoding.PEM,s.PrivateFormat.PKCS8,s.BestAvailableEncryption(password)))
            public.write_bytes(pub.public_bytes(s.Encoding.PEM,s.PublicFormat.SubjectPublicKeyInfo))
            fp=hashlib.sha256(pub.public_bytes(s.Encoding.Raw,s.PublicFormat.Raw)).hexdigest()
            r.sign(archive,"a"*40,private,sig,password)
            self.assertTrue(r.verify(archive,"a"*40,public,sig,fp)["signature_verified"])
            with self.assertRaises(ValueError): r.verify(archive,"a"*40,public,sig,"0"*64)
            archive.write_bytes(b"modified")
            with self.assertRaises(InvalidSignature): r.verify(archive,"a"*40,public,sig,fp)
