"""Authenticated encryption of explicit backup files, not live databases."""
import argparse
import getpass
import os
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC=b"NUMIDIA-VAULT-1\x00"
LIMIT=128*1024*1024

def key(password,salt):
    if not isinstance(password,str) or not 16<=len(password)<=1024:
        raise ValueError("Password must contain 16 to 1024 characters")
    return Scrypt(salt=salt,length=32,n=2**17,r=8,p=1).derive(password.encode("utf-8"))

def read(path,limit):
    with Path(path).open("rb") as f: data=f.read(limit+1)
    if len(data)>limit: raise ValueError("File exceeds vault size limit")
    return data

def write_new(path,data):
    with Path(path).open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    return Path(path)

def encrypt(source,destination,password):
    data=read(source,LIMIT)
    salt=os.urandom(16)
    nonce=os.urandom(12)
    header=MAGIC+salt+nonce
    encrypted=AESGCM(key(password,salt)).encrypt(nonce,data,header)
    return write_new(destination,header+encrypted)

def decrypt(source,destination,password):
    data=read(source,LIMIT+len(MAGIC)+44)
    n=len(MAGIC)
    if not data.startswith(MAGIC) or len(data)<n+44:
        raise ValueError("Invalid vault format")
    salt,nonce=data[n:n+16],data[n+16:n+28]
    plain=AESGCM(key(password,salt)).decrypt(nonce,data[n+28:],data[:n+28])
    return write_new(destination,plain)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("operation",choices=["encrypt","decrypt"])
    p.add_argument("source")
    p.add_argument("destination")
    a=p.parse_args()
    password=getpass.getpass("Vault password: ")
    if a.operation=="encrypt" and password!=getpass.getpass("Confirm password: "):
        p.error("Passwords differ")
    print((encrypt if a.operation=="encrypt" else decrypt)(a.source,a.destination,password))
