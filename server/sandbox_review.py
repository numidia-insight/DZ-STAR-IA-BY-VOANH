"""Static review only. Not a runtime sandbox or proof of safety."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path.home()/"STARTRECK"/"proposals"
SENSITIVE={"os","sys","subprocess","socket","ctypes","pickle","marshal","importlib","requests","httpx","urllib","shutil","pathlib","builtins"}
CALLS={"eval","exec","compile","open","__import__","getattr","setattr","delattr","globals","locals","breakpoint"}

def review(code):
    if not isinstance(code,str) or len(code)>64000:
        raise ValueError("Invalid source size")
    findings=[]
    try:
        tree=ast.parse(code)
    except (SyntaxError,RecursionError,ValueError):
        return {"syntax":"invalid","findings":[],"executed":False,"approved":False}
    for node in ast.walk(tree):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            names=[a.name for a in node.names] if isinstance(node,ast.Import) else [node.module or ""]
            for name in names:
                if name.split(".")[0] in SENSITIVE:
                    findings.append({"line":node.lineno,"kind":"sensitive_import","name":name})
        if isinstance(node,ast.Call):
            name=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ""
            if name in CALLS:
                findings.append({"line":node.lineno,"kind":"sensitive_call","name":name})
        if isinstance(node,ast.Attribute) and node.attr.startswith("__"):
            findings.append({"line":node.lineno,"kind":"dunder_access","name":node.attr})
    return {"syntax":"valid","findings":findings[:500],"executed":False,"approved":False}

def archive(code,explanation=""):
    report=review(code)
    digest=hashlib.sha256(code.encode("utf-8")).hexdigest()
    ROOT.mkdir(parents=True,exist_ok=True)
    path=ROOT/(digest+".json")
    payload={"id":digest,"code":code,"explanation":str(explanation)[:8000],"review":report}
    try:
        with path.open("x",encoding="utf-8") as f: json.dump(payload,f,ensure_ascii=False)
    except FileExistsError:
        pass
    return payload
