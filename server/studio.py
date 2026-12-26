"""Local multimedia adapters. Explicitly provision trusted executables and models."""
import argparse
import asyncio
import os
from pathlib import Path
import tempfile
import wave

def configured(name):
    value=os.environ.get(name,"")
    p=Path(value)
    if not value or not p.is_absolute() or not p.is_file():
        raise RuntimeError("Configure a trusted absolute file path: "+name)
    return str(p)

async def run(exe,args,stdin=None,timeout=600):
    with tempfile.TemporaryFile() as log:
        proc=await asyncio.create_subprocess_exec(exe,*args,stdin=asyncio.subprocess.PIPE if stdin is not None else asyncio.subprocess.DEVNULL,stdout=log,stderr=log)
        try:
            await asyncio.wait_for(proc.communicate(stdin),timeout)
        except (asyncio.TimeoutError,asyncio.CancelledError):
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
            raise
        if proc.returncode:
            raise RuntimeError("Local multimedia engine failed: "+str(proc.returncode))

async def transcribe(source,language="auto"):
    source=Path(source).resolve(strict=True)
    if source.suffix.lower()!=".wav" or source.stat().st_size>200*1024*1024:
        raise ValueError("Expected WAV up to 200 MiB")
    if language not in {"auto","fr","ar","en"}:
        raise ValueError("Unsupported language")
    with wave.open(str(source),"rb") as w:
        if w.getnframes()/w.getframerate()>3600:
            raise ValueError("Audio exceeds one hour")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"transcript"
        await run(configured("DZ_STAR_WHISPER_EXE"),["-m",configured("DZ_STAR_WHISPER_MODEL"),"-f",str(source),"-l",language,"-otxt","-of",str(out)])
        with out.with_suffix(".txt").open(encoding="utf-8") as f:
            return f.read(1000000)

async def speak(text,destination):
    if not text.strip() or len(text)>12000:
        raise ValueError("Invalid text length")
    dest=Path(destination).resolve()
    if dest.suffix.lower()!=".wav" or dest.exists():
        raise ValueError("Choose a new WAV destination")
    model=configured("DZ_STAR_PIPER_MODEL")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"voice.wav"
        await run(configured("DZ_STAR_PIPER_EXE"),["--model",model,"--output_file",str(out)],text.encode("utf-8"))
        with wave.open(str(out),"rb") as w:
            if w.getnframes()==0: raise ValueError("Empty audio")
        with dest.open("xb") as f, out.open("rb") as src:
            import shutil
            shutil.copyfileobj(src,f)
    return dest

async def ocr(source,language="fra+ara+eng"):
    source=Path(source).resolve(strict=True)
    if source.suffix.lower() not in {".png",".jpg",".jpeg",".tif",".tiff"} or source.stat().st_size>20*1024*1024:
        raise ValueError("Expected image up to 20 MiB")
    if language not in {"fra","ara","eng","fra+ara+eng"}:
        raise ValueError("Unsupported OCR language")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"ocr"
        await run(configured("DZ_STAR_TESSERACT_EXE"),[str(source),str(out),"-l",language],timeout=120)
        with out.with_suffix(".txt").open(encoding="utf-8") as f:
            return f.read(1000000)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="action",required=True)
    t=sub.add_parser("transcribe")
    t.add_argument("source")
    t.add_argument("--language",default="auto")
    s=sub.add_parser("speak")
    s.add_argument("text")
    s.add_argument("destination")
    o=sub.add_parser("ocr")
    o.add_argument("source")
    o.add_argument("--language",default="fra+ara+eng")
    a=p.parse_args()
    print(asyncio.run(transcribe(a.source,a.language) if a.action=="transcribe" else ocr(a.source,a.language) if a.action=="ocr" else speak(a.text,a.destination)))
