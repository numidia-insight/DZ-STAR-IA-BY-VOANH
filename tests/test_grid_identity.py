import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from server.grid_identity import Challenges
class GridTests(unittest.TestCase):
    def test_proof(self):
        now=[0]
        c=Challenges(lambda:now[0])
        key=Ed25519PrivateKey.generate()
        pub=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
        nonce=c.issue("PC",pub)
        sig=key.sign(c.message("PC",nonce))
        self.assertTrue(c.verify("PC",nonce,sig))
        self.assertFalse(c.verify("PC",nonce,sig))
        nonce=c.issue("PC",pub)
        self.assertFalse(c.verify("PC",nonce,b"x"*64))
        nonce=c.issue("PC",pub)
        now[0]=121
        self.assertFalse(c.verify("PC",nonce,key.sign(c.message("PC",nonce))))
