"""Manual private infrastructure inventory. No network calls or remote execution."""
import ipaddress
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
        return [{"name":n,"address":a,"kind":k,"status":"unverified"} for n,a,k in c.execute("SELECT name,address,kind FROM nodes ORDER BY name")]
def remove(name):
    with closing(connect()) as c,c:
        return c.execute("DELETE FROM nodes WHERE name=?",(name,)).rowcount==1
