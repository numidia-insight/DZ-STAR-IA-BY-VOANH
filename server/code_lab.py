"""Generate Python proposals locally; never execute generated code."""
import argparse
import ast
import asyncio
import json
from . import fleet, sandbox_review

async def propose(task):
    if fleet.PROVIDER != "ollama":
        raise RuntimeError("Code lab requires local inference")
    if not task.strip() or len(task)>12000:
        raise ValueError("Invalid task length")
    f=fleet.Flotte()
    f.charger()
    try:
        answer=await f.call([{"role":"system","content":"Return only a JSON object with keys code and explanation. Python source only. Do not execute anything."},{"role":"user","content":task}],max_tokens=4096,temperature=0.2,segments=1,role="coding")
        result=fleet.extraire_json(answer)
        if not isinstance(result,dict) or not isinstance(result.get("code"),str):
            raise ValueError("Invalid model response")
        code=result["code"]
        if len(code)>64000:
            raise ValueError("Code too large")
        try:
            ast.parse(code)
            syntax="valid"
        except SyntaxError:
            syntax="invalid"
        proposal=sandbox_review.archive(code,result.get("explanation",""))
        return {"code":code,"explanation":proposal["explanation"],"syntax":syntax,"executed":False,"id":proposal["id"],"review":proposal["review"]}
    finally:
        if f.client is not None:
            await f.client.aclose()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task")
    args=p.parse_args()
    print(json.dumps(asyncio.run(propose(args.task)),ensure_ascii=False,indent=2))
