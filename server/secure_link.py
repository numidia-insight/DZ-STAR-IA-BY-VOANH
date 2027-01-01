"""Transport primitives only: no listener, discovery or remote execution."""
import ssl
import hashlib
import hmac
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat

def context(ca,cert,key,server=False,password=None):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    ctx.verify_mode=ssl.CERT_REQUIRED
    ctx.load_verify_locations(cafile=str(ca))
    ctx.load_cert_chain(certfile=str(cert),keyfile=str(key),password=password)
    return ctx

def verify_peer(sock,expected_fingerprint):
    """Call only after a successful mutually authenticated TLS handshake."""
    if sock.version()!="TLSv1.3": raise ValueError("TLS 1.3 required")
    der=sock.getpeercert(binary_form=True)
    if not der: raise ValueError("Peer certificate required")
    key=x509.load_der_x509_certificate(der).public_key()
    if not isinstance(key,Ed25519PublicKey): raise ValueError("Ed25519 peer key required")
    fingerprint=hashlib.sha256(key.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
    if not isinstance(expected_fingerprint,str) or not hmac.compare_digest(fingerprint,expected_fingerprint.lower()):
        raise ValueError("Peer key not enrolled")
    return fingerprint
