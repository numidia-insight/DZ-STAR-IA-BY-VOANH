"""Offline release signing. Keys are provisioned separately; never stored in Git."""
import argparse
import getpass
import hashlib
import json
import re
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

def payload(archive,commit):
    if not re.fullmatch(r"[a-f0-9]{40}",commit): raise ValueError("Invalid commit")
    with Path(archive).open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    return json.dumps({"domain":"NUMIDIA-AI-release-v1","commit":commit,"sha256":digest},sort_keys=True,separators=(",",":")).encode("ascii")

def sign(archive,commit,key_path,destination,password):
    key=serialization.load_pem_private_key(Path(key_path).read_bytes(),password=password)
    if not isinstance(key,Ed25519PrivateKey): raise ValueError("Ed25519 key required")
    signature=key.sign(payload(archive,commit))
    with Path(destination).open("xb") as f: f.write(signature)

def verify(archive,commit,public_path,signature_path,fingerprint):
    key=serialization.load_pem_public_key(Path(public_path).read_bytes())
    if not isinstance(key,Ed25519PublicKey): raise ValueError("Ed25519 key required")
    raw=key.public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
    if hashlib.sha256(raw).hexdigest()!=fingerprint: raise ValueError("Untrusted public key")
    with Path(signature_path).open("rb") as f: signature=f.read(65)
    if len(signature)!=64: raise ValueError("Invalid signature size")
    key.verify(signature,payload(archive,commit))
    return {"signature_verified":True,"commit":commit,"production_approved":False}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="op",required=True)
    s=sub.add_parser("sign")
    for n in ("archive","commit","key","signature"): s.add_argument(n)
    v=sub.add_parser("verify")
    for n in ("archive","commit","key","signature","fingerprint"): v.add_argument(n)
    a=p.parse_args()
    if a.op=="sign":
        password=getpass.getpass("Encrypted private key password: ").encode()
        if not password: raise ValueError("Encrypted private key required")
        sign(a.archive,a.commit,a.key,a.signature,password)
    else: print(json.dumps(verify(a.archive,a.commit,a.key,a.signature,a.fingerprint)))
