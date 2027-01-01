"""Deterministic weighted min-max scoring, with explicit criterion directions."""
import math

def rank(criteria,alternatives):
    if not 1<=len(criteria)<=50 or not 1<=len(alternatives)<=1000:
        raise ValueError("Invalid dimensions")
    names=[c["name"] for c in criteria]
    if len(set(names))!=len(names) or any(not isinstance(n,str) or not n.strip() for n in names):
        raise ValueError("Invalid criteria")
    weights=[float(c["weight"]) for c in criteria]
    if any(not math.isfinite(w) or w<0 or w>1e6 for w in weights) or not sum(weights):
        raise ValueError("Invalid weights")
    if any(c["direction"] not in {"benefit","cost"} for c in criteria):
        raise ValueError("Invalid direction")
    labels=[a["name"] for a in alternatives]
    if len(set(labels))!=len(labels): raise ValueError("Duplicate alternatives")
    matrix=[[float(a["values"][n]) for n in names] for a in alternatives]
    if any(not math.isfinite(v) or abs(v)>1e100 for row in matrix for v in row):
        raise ValueError("Invalid values")
    bounds=[(min(col),max(col)) for col in zip(*matrix)]
    total=sum(weights)
    results=[]
    for label,row in zip(labels,matrix):
        contributions={}
        for c,v,w,(lo,hi) in zip(criteria,row,weights,bounds):
            normalized=(v-lo)/(hi-lo) if hi!=lo else 0.5
            if c["direction"]=="cost": normalized=1-normalized
            contributions[c["name"]]=100*normalized*w/total
        results.append({"name":label,"score":sum(contributions.values()),"contributions":contributions})
    return {"method":"weighted_minmax","results":sorted(results,key=lambda x:-x["score"]),"constant_criteria":[n for n,(lo,hi) in zip(names,bounds) if lo==hi]}
