"""Framing for already authenticated streams; never opens sockets."""
import asyncio
import json
import struct
MAX_FRAME=256*1024

def encode(message):
    if not isinstance(message,dict): raise ValueError("Object required")
    raw=json.dumps(message,ensure_ascii=False,allow_nan=False).encode("utf-8")
    if not 1<=len(raw)<=MAX_FRAME: raise ValueError("Frame too large")
    return struct.pack("!I",len(raw))+raw

async def read(reader,timeout=15):
    if not 1<=timeout<=200: raise ValueError('Invalid timeout')
    async with asyncio.timeout(timeout):
        size=struct.unpack("!I",await reader.readexactly(4))[0]
        if not 1<=size<=MAX_FRAME: raise ValueError("Invalid frame size")
        raw=await reader.readexactly(size)
        def unique(pairs):
            obj={}
            for k,v in pairs:
                if k in obj: raise ValueError("Duplicate key")
                obj[k]=v
            return obj
        def reject(value): raise ValueError("Nonfinite number")
        obj=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
        if not isinstance(obj,dict): raise ValueError("Object required")
        return obj

async def write(writer,message):
    writer.write(encode(message))
    await asyncio.wait_for(writer.drain(),15)
