"""Local document retrieval; no remote embeddings or automatic file discovery."""
import asyncio
import hashlib
import io
import zipfile
import xml.etree.ElementTree as ET
import json
import math
import re
import unicodedata
import os
import sqlite3
from contextlib import closing
from pathlib import Path
import httpx
from . import inference_gate

ROOT = Path.home() / "STARTRECK" / "knowledge"
MODEL = os.environ.get("DZ_STAR_EMBED_MODEL", "bge-m3")
MAX_BYTES = 2 * 1024 * 1024

def database(workspace="default"):
    if not isinstance(workspace,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",workspace):
        raise ValueError("Invalid workspace")
    return ROOT / ("index.sqlite" if workspace=="default" else "workspace-"+workspace.encode("ascii").hex()+".sqlite")

def connect(workspace="default"):
    path=database(workspace)
    ROOT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS chunks (id TEXT PRIMARY KEY, source TEXT, body TEXT, model TEXT, vector TEXT)")
    return db

async def embed(texts):
    async with inference_gate.gate():
        async with httpx.AsyncClient(trust_env=False, timeout=120) as client:
            r = await client.post("http://127.0.0.1:11434/api/embed", json={"model": MODEL, "input": texts})
            r.raise_for_status()
            vectors = r.json()["embeddings"]
    if len(vectors) != len(texts) or any(not v or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in v) for v in vectors):
        raise ValueError("Invalid embeddings")
    return vectors

def chunks(text):
    return [text[i:i+1600] for i in range(0,len(text),1400) if text[i:i+1600].strip()]

def extract(raw, suffix):
    if suffix in {".txt", ".md", ".csv", ".json"}:
        return raw.decode("utf-8-sig")
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(raw), strict=True)
        if reader.is_encrypted or len(reader.pages)>200:
            raise ValueError("Encrypted or oversized PDF")
        parts = []
        size = 0
        for i,page in enumerate(reader.pages,1):
            t = page.extract_text() or ""
            size += len(t)
            if size > MAX_BYTES:
                raise ValueError("Extracted PDF text too large")
            parts.append(f"[Page {i}]\\n{t}")
        if not any(p.strip() for p in [x.split("\\n",1)[-1] for x in parts]):
            raise ValueError("PDF has no extractable text; OCR required")
        return "\\n".join(parts)
    if suffix not in {".docx", ".xlsx", ".pptx"}:
        raise ValueError("Unsupported document format")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries)>1000 or sum(e.file_size for e in entries)>20*1024*1024:
            raise ValueError("Office archive too large")
        selected = []
        for e in entries:
            name = e.filename
            if (suffix == ".docx" and name == "word/document.xml"
                or suffix == ".xlsx" and (name == "xl/sharedStrings.xml" or name.startswith("xl/worksheets/sheet") and name.endswith(".xml"))
                or suffix == ".pptx" and name.startswith("ppt/slides/slide") and name.endswith(".xml")):
                data = archive.read(e)
                if b"<!DOCTYPE" in data.replace(b"\x00",b"").upper() or b"<!ENTITY" in data.replace(b"\x00",b"").upper():
                    raise ValueError("XML declarations forbidden")
                root = ET.fromstring(data)
                selected.extend(node.text for node in root.iter() if node.tag.rsplit("}",1)[-1] in {"t","v"} and node.text)
        return "\n".join(selected)[:MAX_BYTES]

async def ingest(path, workspace="default"):
    database(workspace)
    path = Path(path)
    if path.suffix.lower() not in {".txt", ".md", ".csv", ".json", ".docx", ".xlsx", ".pptx", ".pdf"}:
        raise ValueError("Unsupported document format")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Document too large")
    return await ingest_bytes(path.name,raw,workspace)

async def ingest_bytes(name,raw,workspace="default"):
    database(workspace)
    if not isinstance(name,str) or not re.fullmatch(r"[^/\\\\\x00-\x1f]{1,200}",name) or len(raw)>MAX_BYTES:
        raise ValueError("Invalid document")
    parts = chunks(await asyncio.to_thread(extract,raw,Path(name).suffix.lower()))
    if not parts: raise ValueError("Empty document")
    source = name + ":" + hashlib.sha256(raw).hexdigest()[:16]
    records=[]
    for i in range(0,len(parts),16):
        batch = parts[i:i+16]
        vectors = await embed(batch)
        records.extend((MODEL+":"+source+":"+str(i+j),source,t,MODEL,json.dumps(v)) for j,(t,v) in enumerate(zip(batch,vectors)))
    with closing(connect(workspace)) as db, db:
        db.executemany("INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?)",records)
    return len(parts)

def cosine(a,b):
    if len(a)!=len(b): return -1
    norm = math.sqrt(sum(x*x for x in a)*sum(x*x for x in b))
    return sum(x*y for x,y in zip(a,b))/norm if norm else -1

def terms(text):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",text).casefold()))

def rank_hybrid(question,q,rows,limit=6):
    words=terms(question)
    ranked=[]
    for cid,s,t,v in rows:
        semantic=cosine(q,json.loads(v)) if q is not None else -1
        lexical=len(words & terms(t))/max(1,len(words))
        if semantic<=0.25 and lexical<=0: continue
        combined=0.7*max(0,semantic)+0.3*lexical if q is not None else lexical
        ranked.append((combined,cid,s,t,semantic,lexical))
    ranked.sort(key=lambda x:(-x[0],x[1]))
    return [{"titre":s,"texte":t,"moteur":"local","score_source":round(score,3),"chunk_id":cid,"semantic_score":round(sem,3) if q is not None else None,"lexical_score":round(lex,3),"retrieval":"hybrid" if q is not None else "lexical"} for score,cid,s,t,sem,lex in ranked[:max(1,min(limit,12))]]

async def search(question, limit=6, workspace="default"):
    if not database(workspace).exists(): return []
    try:
        q = (await embed([question[:8000]]))[0]
    except (httpx.HTTPError,ValueError,TimeoutError):
        q = None
    with closing(connect(workspace)) as db, db:
        rows = db.execute("SELECT id,source,body,vector FROM chunks WHERE model=? ORDER BY id LIMIT 20000",(MODEL,)).fetchall()
    return rank_hybrid(question,q,rows,limit)

def sources(workspace="default"):
    if not database(workspace).exists(): return []
    with closing(connect(workspace)) as db, db:
        return db.execute("SELECT source,model,count(*) FROM chunks GROUP BY source,model ORDER BY source").fetchall()

def remove(source, workspace="default"):
    if not database(workspace).exists(): return 0
    with closing(connect(workspace)) as db, db:
        db.execute("PRAGMA secure_delete=ON")
        return db.execute("DELETE FROM chunks WHERE source=?", (source,)).rowcount

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="*")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--workspace",default="default")
    parser.add_argument("--remove")
    args = parser.parse_args()
    if args.list:
        for row in sources(args.workspace): print(*row, sep=" | ")
    if args.remove: print(remove(args.remove,args.workspace), "chunks removed")
    for path in args.files:
        print(path, asyncio.run(ingest(path,args.workspace)), "chunks")
