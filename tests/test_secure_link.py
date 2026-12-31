import unittest,datetime,hashlib
from unittest.mock import Mock
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from server.secure_link import verify_peer

class LinkTests(unittest.TestCase):
    def test_pin(self):
        key=Ed25519PrivateKey.generate()
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"test")])
        now=datetime.datetime.now(datetime.timezone.utc)
        cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1).not_valid_before(now-datetime.timedelta(minutes=1)).not_valid_after(now+datetime.timedelta(minutes=1)).sign(key,None)
        fp=hashlib.sha256(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
        sock=Mock()
        sock.version.return_value="TLSv1.3"
        sock.getpeercert.return_value=cert.public_bytes(Encoding.DER)
        self.assertEqual(verify_peer(sock,fp),fp)
        with self.assertRaises(ValueError): verify_peer(sock,"0"*64)
        sock.version.return_value="TLSv1.2"
        with self.assertRaises(ValueError): verify_peer(sock,fp)
