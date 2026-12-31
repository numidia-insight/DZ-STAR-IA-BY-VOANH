"""Offline-verifiable node identity proof. No network transport or job execution."""
import secrets
import time
import threading
import base64
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

class Challenges:
    def __init__(self,clock=time.monotonic):
        self.clock=clock
        self.pending={}
        self.lock=threading.Lock()
    def issue(self,node,public_key):
        if not isinstance(public_key,bytes) or len(public_key)!=32: raise ValueError("Invalid public key")
        if not isinstance(node,str) or not 1<=len(node)<=64: raise ValueError("Invalid node")
        with self.lock:
            now=self.clock()
            self.pending={k:v for k,v in self.pending.items() if v[2]>now}
            if len(self.pending)>=64: raise ValueError("Challenge limit")
            nonce=secrets.token_hex(32)
            self.pending[nonce]=(node,public_key,now+120)
        return nonce
    @staticmethod
    def message(node,nonce):
        return b"NUMIDIA-GRID-IDENTITY-v1\x00"+node.encode("utf-8")+b"\x00"+nonce.encode("ascii")
    def verify(self,node,nonce,signature):
        with self.lock:
            record=self.pending.pop(nonce,None)
        if record is None or record[0]!=node or record[2]<=self.clock(): return False
        if not isinstance(signature,bytes) or len(signature)!=64: return False
        try:
            Ed25519PublicKey.from_public_bytes(record[1]).verify(signature,self.message(node,nonce))
            return True
        except (InvalidSignature,ValueError): return False
