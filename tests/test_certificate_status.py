import unittest,tempfile,datetime as dt
from pathlib import Path
from server import grid_ca,certificate_status
class CertificateStatusTests(unittest.TestCase):
    def test_status(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ca"
            grid_ca.create(p,b"test-password-123456")
            pem=(p/"ca.pem").read_bytes()
            r=certificate_status.inspect(pem)
            self.assertEqual(r["status"],"within_validity")
            self.assertFalse(r["authorized"])
            end=dt.datetime.fromisoformat(r["expires"])
            self.assertEqual(certificate_status.inspect(pem,end-dt.timedelta(days=1))["status"],"renew_soon")
            self.assertEqual(certificate_status.inspect(pem,end)["status"],"expired")
            with self.assertRaises(ValueError): certificate_status.inspect(b"x"*16385)
