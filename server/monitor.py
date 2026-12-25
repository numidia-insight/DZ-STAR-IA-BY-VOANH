"""Read-only local resource telemetry."""
import shutil
import os
import subprocess
import csv
import io
from pathlib import Path
import psutil

def gpu_snapshot():
    exe=os.environ.get("DZ_STAR_NVIDIA_SMI","")
    if not exe or not Path(exe).is_absolute() or not Path(exe).is_file():
        return {"status":"not_configured","devices":[]}
    try:
        p=subprocess.run([exe,"--query-gpu=name,memory.total,memory.free,utilization.gpu","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=3,check=True)
        devices=[]
        for row in csv.reader(io.StringIO(p.stdout)):
            if len(row)!=4: continue
            name,total,free,util=row
            devices.append({"name":name.strip(),"total_mib":int(total),"free_mib":int(free),"percent":int(util)})
        return {"status":"ok","devices":devices}
    except (OSError,ValueError,subprocess.SubprocessError):
        return {"status":"unavailable","devices":[]}

def snapshot():
    ram=psutil.virtual_memory()
    disk=shutil.disk_usage(Path.home())
    return {"cpu":{"logical":os.cpu_count(),"percent":psutil.cpu_percent(interval=None)},
            "ram":{"total":ram.total,"available":ram.available,"percent":ram.percent},
            "disk":{"total":disk.total,"free":disk.free},
            "gpu":gpu_snapshot(),
            "process":{"rss":psutil.Process().memory_info().rss}}
