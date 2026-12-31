import unittest,datetime,tempfile,ssl,hashlib
from pathlib import Path
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat,PrivateFormat,NoEncryption
from server.secure_link import context,verify_peer

class MutualTLS(unittest.TestCase):
    def test_handshake(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            now=datetime.datetime.now(datetime.timezone.utc)
            ca=Ed25519PrivateKey.generate()
            name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"Grid test CA")])
            def builder(subject,key):
                return x509.CertificateBuilder().subject_name(subject).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1)).not_valid_after(now+datetime.timedelta(days=1))
            cacert=builder(name,ca).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).sign(ca,None)
            (root/"ca.pem").write_bytes(cacert.public_bytes(Encoding.PEM))
            def peer(label):
                key=Ed25519PrivateKey.generate()
                subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)])
                cert=builder(subject,key).add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True).add_extension(x509.SubjectAlternativeName([x509.DNSName(label)]),critical=False).sign(ca,None)
                cp=root/(label+".pem")
                kp=root/(label+".key")
                cp.write_bytes(cert.public_bytes(Encoding.PEM))
                kp.write_bytes(key.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,NoEncryption()))
                return cp,kp,hashlib.sha256(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
            sc,sk,sfp=peer("server.test")
            cc,ck,cfp=peer("client.test")
            si,so,ci,co=[ssl.MemoryBIO() for _ in range(4)]
            s=context(root/"ca.pem",sc,sk,server=True).wrap_bio(si,so,server_side=True)
            c=context(root/"ca.pem",cc,ck).wrap_bio(ci,co,server_hostname="server.test")
            done=[False,False]
            for _ in range(100):
                for i,p in enumerate((c,s)):
                    if not done[i]:
                        try: p.do_handshake();done[i]=True
                        except ssl.SSLWantReadError: pass
                si.write(co.read());ci.write(so.read())
                if all(done): break
            self.assertTrue(all(done))
            self.assertEqual(verify_peer(c,sfp),sfp)
            self.assertEqual(verify_peer(s,cfp),cfp)
            with self.assertRaises(ValueError): verify_peer(s,sfp)
            c.write(b"grid test")
            si.write(co.read())
            self.assertEqual(s.read(64),b"grid test")
