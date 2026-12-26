"""Offline video conversion; no arbitrary FFmpeg arguments or network inputs."""
import argparse
import asyncio
import tempfile
import shutil
from pathlib import Path
from .studio import configured,run

FORMATS={".mp4",".mkv",".mov",".webm",".avi"}
MAX_INPUT=500*1024*1024
MAX_OUTPUT=200*1024*1024

async def convert(source,destination,mode="audio"):
    source=Path(source).resolve(strict=True)
    dest=Path(destination).resolve()
    if not source.is_file() or source.suffix.lower() not in FORMATS or not 0<source.stat().st_size<=MAX_INPUT:
        raise ValueError("Invalid video")
    if mode not in {"audio","video"} or dest.suffix.lower()!=(".wav" if mode=="audio" else ".mp4") or dest.exists():
        raise ValueError("Invalid output")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/("output"+dest.suffix.lower())
        args=["-nostdin","-hide_banner","-loglevel","error","-protocol_whitelist","file,pipe","-i",str(source),"-t","3600","-map_metadata","-1","-map_chapters","-1"]
        if mode=="audio":
            args+=["-map","0:a:0","-vn","-ac","1","-ar","16000","-c:a","pcm_s16le"]
        else:
            args+=["-map","0:v:0","-map","0:a:0?","-vf","scale=-2:720","-c:v","libx264","-preset","fast","-crf","25","-c:a","aac","-movflags","+faststart"]
        args+=["-fs",str(MAX_OUTPUT),"-n",str(out)]
        await run(configured("DZ_STAR_FFMPEG_EXE"),args,timeout=900)
        if not out.is_file() or not 0<out.stat().st_size<MAX_OUTPUT: raise ValueError("Invalid or truncated output")
        with dest.open("xb") as target,out.open("rb") as src:
            shutil.copyfileobj(src,target)
    return dest

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("destination")
    p.add_argument("--mode",choices=["audio","video"],default="audio")
    a=p.parse_args()
    print(asyncio.run(convert(a.source,a.destination,a.mode)))
