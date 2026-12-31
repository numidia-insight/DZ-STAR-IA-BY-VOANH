import unittest,tempfile
from pathlib import Path
from cryptography import x509
from server import grid_ca,node_identity
class CATests(unittest.TestCase):
    def test_issue(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            pw=b"test-password-123456"
            grid_ca.create(root/"ca",pw)
            info=node_identity.create(root/"node","worker-01",pw)
            csr=(root/"node"/"node.csr").read_bytes()
            args=(root/"ca",pw,csr,"worker-01",info["fingerprint"])
            with self.assertRaises(ValueError): grid_ca.issue(*args)
            with self.assertRaises(ValueError): grid_ca.issue(*args[:-1],"0"*64,confirmed=True)
            cert=x509.load_pem_x509_certificate(grid_ca.issue(*args,confirmed=True))
            ca=x509.load_pem_x509_certificate((root/"ca"/"ca.pem").read_bytes())
            cert.verify_directly_issued_by(ca)
            self.assertFalse(cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
            self.assertLessEqual((cert.not_valid_after_utc-cert.not_valid_before_utc).days,90)
