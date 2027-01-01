"""Manual private infrastructure inventory. No network calls or remote execution."""
import ipaddress
import hashlib
import hmac
import time
import sqlite3
import re
from pathlib import Path
from contextlib import closing
DB=Path.home()/"STARTRECK"/"nodes.sqlite"
NETWORKS=tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=10)
    c.execute("CREATE TABLE IF NOT EXISTS nodes(name TEXT PRIMARY KEY, address TEXT UNIQUE, kind TEXT)")
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("CREATE TABLE IF NOT EXISTS trust(name TEXT PRIMARY KEY REFERENCES nodes(name) ON DELETE CASCADE, public_key BLOB NOT NULL, enrolled REAL NOT NULL)")
    return c
def register(name,address,kind):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,63}",name): raise ValueError("Invalid name")
    ip=ipaddress.IPv4Address(address)
    if not any(ip in n for n in NETWORKS): raise ValueError("Private IPv4 required")
    if kind not in {"compute","storage"}: raise ValueError("Invalid kind")
    with closing(connect()) as c,c:
        if c.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]>=32: raise ValueError("Inventory full")
        try: c.execute("INSERT INTO nodes VALUES(?,?,?)",(name,str(ip),kind))
        except sqlite3.IntegrityError as e: raise ValueError("Duplicate node") from e
def inventory():
    with closing(connect()) as c:
        return [{"name":n,"address":a,"kind":k,"status":"key_enrolled" if p else "unverified","fingerprint":hashlib.sha256(p).hexdigest() if p else None} for n,a,k,p in c.execute("SELECT nodes.name,address,kind,public_key FROM nodes LEFT JOIN trust ON nodes.name=trust.name ORDER BY nodes.name")]
def remove(name):
    with closing(connect()) as c,c:
        return c.execute("DELETE FROM nodes WHERE name=?",(name,)).rowcount==1


def enroll(name,key_hex,fingerprint):
    if not re.fullmatch(r"[a-fA-F0-9]{64}",key_hex) or not re.fullmatch(r"[a-fA-F0-9]{64}",fingerprint): raise ValueError("Invalid key or fingerprint")
    key=bytes.fromhex(key_hex)
    if not hmac.compare_digest(hashlib.sha256(key).hexdigest(),fingerprint.lower()): raise ValueError("Fingerprint mismatch")
    with closing(connect()) as c,c:
        c.execute("BEGIN IMMEDIATE")
        if not c.execute("SELECT 1 FROM nodes WHERE name=? AND kind='compute'",(name,)).fetchone(): raise ValueError("Unknown compute node")
        if c.execute("SELECT 1 FROM trust WHERE name=? OR public_key=?",(name,key)).fetchone(): raise ValueError("Revoke existing key first; duplicate keys prohibited")
        c.execute("INSERT INTO trust VALUES(?,?,?)",(name,key,time.time()))
def revoke(name):
    with closing(connect()) as c,c:
        return c.execute("DELETE FROM trust WHERE name=?",(name,)).rowcount==1
