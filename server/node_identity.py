"""Generate an encrypted Ed25519 key and CSR locally; never export private key."""
import hashlib
import re
from pathlib import Path
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat,PrivateFormat,BestAvailableEncryption

def create(directory,name,password):
    if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,62}",name): raise ValueError("Invalid node name")
    if not isinstance(password,bytes) or not 16<=len(password)<=256: raise ValueError("Password must contain 16 to 256 bytes")
    directory=Path(directory)
    directory.mkdir(mode=0o700,parents=False,exist_ok=False)
    key=Ed25519PrivateKey.generate()
    raw=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
    csr=x509.CertificateSigningRequestBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,name)])).sign(key,None)
    with (directory/"node.key").open("xb") as f:
        f.write(key.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,BestAvailableEncryption(password)))
    with (directory/"node.csr").open("xb") as f:
        f.write(csr.public_bytes(Encoding.PEM))
    return {"name":name,"public_key":raw.hex(),"fingerprint":hashlib.sha256(raw).hexdigest(),"certificate_issued":False}
