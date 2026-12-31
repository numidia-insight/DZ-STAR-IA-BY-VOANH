"""Offline CA primitives. No automatic enrollment or network service."""
import datetime as dt
import hashlib
import hmac
import re
from pathlib import Path
from cryptography import x509
from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat,PrivateFormat,BestAvailableEncryption,load_pem_private_key

def create(directory,password):
    if not isinstance(password,bytes) or not 16<=len(password)<=256: raise ValueError("Invalid password")
    p=Path(directory)
    p.mkdir(mode=0o700,exist_ok=False)
    key=Ed25519PrivateKey.generate()
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"NUMIDIA Private Grid CA")])
    now=dt.datetime.now(dt.timezone.utc)
    cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(minutes=5)).not_valid_after(now+dt.timedelta(days=3650)).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).add_extension(x509.KeyUsage(False,False,False,False,False,True,True,False,False),critical=True).sign(key,None)
    with (p/"ca.key").open("xb") as f: f.write(key.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,BestAvailableEncryption(password)))
    with (p/"ca.pem").open("xb") as f: f.write(cert.public_bytes(Encoding.PEM))
    return cert.fingerprint(__import__("cryptography.hazmat.primitives.hashes",fromlist=["SHA256"]).SHA256()).hex()

def issue(directory,password,csr_pem,name,fingerprint,confirmed=False):
    if confirmed is not True: raise ValueError("Explicit approval required")
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,62}",name): raise ValueError("Invalid name")
    if not isinstance(csr_pem,bytes) or len(csr_pem)>16384: raise ValueError("Invalid CSR")
    csr=x509.load_pem_x509_csr(csr_pem)
    key=csr.public_key()
    if not csr.is_signature_valid or not isinstance(key,Ed25519PublicKey): raise ValueError("Invalid CSR signature or key")
    if csr.subject!=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,name)]): raise ValueError("Identity mismatch")
    actual=hashlib.sha256(key.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
    if not isinstance(fingerprint,str) or not hmac.compare_digest(actual,fingerprint.lower()): raise ValueError("Fingerprint mismatch")
    p=Path(directory)
    ca=x509.load_pem_x509_certificate((p/"ca.pem").read_bytes())
    signer=load_pem_private_key((p/"ca.key").read_bytes(),password)
    if not isinstance(signer,Ed25519PrivateKey) or signer.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)!=ca.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw): raise ValueError("CA key mismatch")
    now=dt.datetime.now(dt.timezone.utc)
    end=min(now+dt.timedelta(days=90),ca.not_valid_after_utc)
    if not ca.not_valid_before_utc<=now<end: raise ValueError("CA expired")
    cert=x509.CertificateBuilder().subject_name(csr.subject).issuer_name(ca.subject).public_key(key).serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(minutes=5)).not_valid_after(end).add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True).add_extension(x509.SubjectAlternativeName([x509.DNSName(name)]),critical=False).add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH,ExtendedKeyUsageOID.SERVER_AUTH]),critical=False).sign(signer,None)
    return cert.public_bytes(Encoding.PEM)
