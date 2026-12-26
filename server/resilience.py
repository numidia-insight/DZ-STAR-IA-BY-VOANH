"""Read-only resilience diagnostics. Never repairs or deletes data."""
import json
import shutil
import sqlite3
import time
from pathlib import Path
from contextlib import closing
from . import recovery

def inspect(root=None):
    root=Path(root or recovery.ROOT).absolute()
    if not root.is_dir(): return {"status":"not_initialized","databases":[],"repair_performed":False}
    candidates=[root/n for n in sorted(recovery.DATABASES)]
    candidates.extend(sorted((root/"knowledge").glob("workspace-*.sqlite")))
    rows=[]
    for p in candidates[:2000]:
        name=p.relative_to(root).as_posix()
        if not recovery.is_database(name): continue
        if p.is_symlink() or p.parent.is_symlink():
            rows.append({"database":name,"status":"unsafe_path"});continue
        if not p.is_file(): continue
        deadline=time.monotonic()+10
        try:
            with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=2)) as db:
                db.execute("PRAGMA query_only=ON")
                db.set_progress_handler(lambda: int(time.monotonic()>deadline),1000)
                ok=db.execute("PRAGMA quick_check(1)").fetchall()==[("ok",)]
            rows.append({"database":name,"status":"ok" if ok else "integrity_failed"})
        except (sqlite3.Error,OSError):
            rows.append({"database":name,"status":"unavailable_or_corrupt"})
    disk=shutil.disk_usage(root)
    low=disk.free<2*1024**3 or disk.free/max(1,disk.total)<0.05
    truncated=len(candidates)>2000
    return {"status":"attention_required" if low or truncated or any(r["status"]!="ok" for r in rows) else "ok","databases":rows,"disk_free_bytes":disk.free,"low_disk_space":low,"inventory_truncated":truncated,"repair_performed":False,"backup_verified":False}

if __name__=="__main__":
    print(json.dumps(inspect(),indent=2))
