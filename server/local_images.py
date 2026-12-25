"""Offline image adapter; requires a trusted stable-diffusion.cpp CLI and model."""
import asyncio
import argparse
from pathlib import Path
import tempfile
import shutil
from .studio import configured, run

async def generate(prompt,destination,width=768,height=768):
    if not prompt.strip() or len(prompt)>4000:
        raise ValueError("Invalid prompt")
    if width not in {512,768,1024} or height not in {512,768,1024}:
        raise ValueError("Unsupported dimensions")
    dest=Path(destination).resolve()
    if dest.suffix.lower()!=".png" or dest.exists():
        raise ValueError("Choose a new PNG destination")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"image.png"
        await run(configured("DZ_STAR_SD_EXE"),["-m",configured("DZ_STAR_SD_MODEL"),"-p",prompt,"-W",str(width),"-H",str(height),"--steps","25","-o",str(out)],timeout=900)
        if out.stat().st_size>30*1024*1024:
            raise ValueError("Image too large")
        with out.open("rb") as src:
            if src.read(8)!=bytes.fromhex("89504e470d0a1a0a"):
                raise ValueError("Invalid PNG")
            src.seek(0)
            with dest.open("xb") as target:
                shutil.copyfileobj(src,target)
    return dest

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("prompt")
    p.add_argument("destination")
    p.add_argument("--width",type=int,default=768)
    p.add_argument("--height",type=int,default=768)
    a=p.parse_args()
    print(asyncio.run(generate(a.prompt,a.destination,a.width,a.height)))
