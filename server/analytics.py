"""Deterministic local CSV profiling. No network or generated code execution."""
import csv
import io
import math
import statistics
from collections import Counter

def profile(text,delimiter=","):
    if not isinstance(text,str) or len(text)>2_000_000 or delimiter not in {",",";","\t"}:
        raise ValueError("Invalid CSV")
    reader=csv.reader(io.StringIO(text),delimiter=delimiter,strict=True)
    header=next(reader,[])
    if not 1<=len(header)<=100 or len(set(header))!=len(header) or any(not h.strip() or len(h)>200 for h in header):
        raise ValueError("Invalid headers")
    columns=[[] for _ in header]
    rows=0
    for row in reader:
        rows+=1
        if rows>20000 or len(row)!=len(header) or any(len(v)>4000 for v in row):
            raise ValueError("Invalid row or size limit")
        for col,v in zip(columns,row): col.append(v.strip())
    result=[]
    for name,col in zip(header,columns):
        present=[v for v in col if v]
        item={"name":name,"missing":rows-len(present),"distinct":len(set(present))}
        try:
            nums=[float(v) for v in present]
            if not nums or not all(math.isfinite(v) and abs(v)<=1e100 for v in nums): raise ValueError()
            mean=statistics.mean(nums)
            sd=statistics.pstdev(nums)
            item.update({"type":"numeric","min":min(nums),"max":max(nums),"mean":mean,"median":statistics.median(nums),"stddev":sd,"outliers_3sigma":sum(abs(v-mean)>3*sd for v in nums) if sd else 0})
        except (ValueError,OverflowError):
            item.update({"type":"text","top_values":[{"value":v,"count":n} for v,n in Counter(present).most_common(10)]})
        result.append(item)
    return {"rows":rows,"columns":result}
