"""Read-only local resource telemetry."""
import shutil
import os
from pathlib import Path
import psutil

def snapshot():
    ram=psutil.virtual_memory()
    disk=shutil.disk_usage(Path.home())
    return {"cpu":{"logical":os.cpu_count(),"percent":psutil.cpu_percent(interval=None)},
            "ram":{"total":ram.total,"available":ram.available,"percent":ram.percent},
            "disk":{"total":disk.total,"free":disk.free},
            "gpu":{"status":"not_measured"},
            "process":{"rss":psutil.Process().memory_info().rss}}
