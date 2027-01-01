"""Read-only certificate inspection; not an authorization decision."""
import datetime as dt
import hashlib
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat

def inspect(pem,now=None):
    if not isinstance(pem,bytes) or not 1<=len(pem)<=16384: raise ValueError("Invalid certificate size")
    cert=x509.load_pem_x509_certificate(pem)
    key=cert.public_key()
    if not isinstance(key,Ed25519PublicKey): raise ValueError("Ed25519 required")
    now=now or dt.datetime.now(dt.timezone.utc)
    remaining=(cert.not_valid_after_utc-now).total_seconds()
    status="not_yet_valid" if now<cert.not_valid_before_utc else "expired" if remaining<=0 else "renew_soon" if remaining<=14*86400 else "within_validity"
    return {"subject":cert.subject.rfc4514_string(),"issuer":cert.issuer.rfc4514_string(),"fingerprint":hashlib.sha256(key.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest(),"expires":cert.not_valid_after_utc.isoformat(),"status":status,"signature_verified":False,"authorized":False}
