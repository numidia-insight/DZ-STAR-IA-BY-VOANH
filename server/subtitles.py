"""Offline Whisper subtitles with validated timestamps and plain-text cues."""
import asyncio
import re
import tempfile
import wave
from pathlib import Path
from .studio import configured,run

STAMP=r"(\d{2}):(\d{2}):(\d{2}),(\d{3})"
TIMING=re.compile(STAMP+r" --> "+STAMP)

def milliseconds(parts):
    h,m,s,ms=map(int,parts)
    if m>=60 or s>=60: raise ValueError("Invalid timestamp")
    return ((h*60+m)*60+s)*1000+ms

def parse_srt(text):
    if len(text)>2000000: raise ValueError("Subtitle too large")
    blocks=re.split(r"\n[ \t]*\n",text.replace("\r\n","\n").strip())
    cues=[]
    for block in blocks:
        lines=block.splitlines()
        if len(lines)<3 or not lines[0].isdigit(): raise ValueError("Invalid cue")
        match=TIMING.fullmatch(lines[1])
        if not match: raise ValueError("Invalid timing")
        start,end=milliseconds(match.groups()[:4]),milliseconds(match.groups()[4:])
        if not 0<=start<end<=3600000 or cues and start<cues[-1]["start_ms"]: raise ValueError("Invalid cue order")
        body="\n".join(lines[2:]).strip()
        if not body or len(body)>4000: raise ValueError("Invalid cue text")
        cues.append({"start_ms":start,"end_ms":end,"text":body})
    if not cues or len(cues)>10000: raise ValueError("Invalid cue count")
    return cues

def timestamp(ms,separator):
    seconds,frac=divmod(ms,1000)
    minutes,s=divmod(seconds,60)
    h,m=divmod(minutes,60)
    return f"{h:02d}:{m:02d}:{s:02d}{separator}{frac:03d}"

def render(cues,format):
    if format not in {"srt","vtt"}: raise ValueError("Invalid format")
    sep="," if format=="srt" else "."
    blocks=[]
    for i,c in enumerate(cues,1):
        body=c["text"].replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        blocks.append(f"{i}\n{timestamp(c['start_ms'],sep)} --> {timestamp(c['end_ms'],sep)}\n{body}")
    return ("WEBVTT\n\n" if format=="vtt" else "")+"\n\n".join(blocks)+"\n"

async def transcribe(source,language="auto"):
    source=Path(source).resolve(strict=True)
    if source.suffix.lower()!=".wav" or source.stat().st_size>200*1024*1024 or language not in {"auto","fr","ar","en"}: raise ValueError("Invalid audio")
    with wave.open(str(source),"rb") as w:
        if w.getnframes()/w.getframerate()>3600: raise ValueError("Audio too long")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"captions"
        await run(configured("DZ_STAR_WHISPER_EXE"),["-m",configured("DZ_STAR_WHISPER_MODEL"),"-f",str(source),"-l",language,"-osrt","-of",str(out)],timeout=900)
        with out.with_suffix(".srt").open(encoding="utf-8-sig") as f:
            cues=parse_srt(f.read(2000001))
    return {"cues":cues,"srt":render(cues,"srt"),"vtt":render(cues,"vtt"),"verified":False}
