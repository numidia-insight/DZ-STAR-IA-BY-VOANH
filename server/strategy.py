"""Scenario analysis using explicit user-supplied weights, not probabilities."""
import math
from . import decision

def analyze(criteria,alternatives,scenarios):
    if not 1<=len(scenarios)<=30 or len(alternatives)>200: raise ValueError("Invalid scenario dimensions")
    base=decision.rank(criteria,alternatives)
    names={c["name"] for c in criteria}
    labels=[s["name"] for s in scenarios]
    if any(not isinstance(n,str) or not n.strip() or len(n)>200 for n in labels) or len(set(labels))!=len(labels): raise ValueError("Invalid scenario names")
    if any(not isinstance(a["name"],str) or not a["name"].strip() for a in alternatives): raise ValueError("Invalid alternative names")
    reports=[]
    aggregate={a["name"]:{"scores":[],"regrets":[],"wins":0} for a in alternatives}
    for s in scenarios:
        weights=s["weights"]
        if not isinstance(weights,dict) or set(weights)!=names: raise ValueError("Scenario must specify every criterion")
        ranked=decision.rank([dict(c,weight=weights[c["name"]]) for c in criteria],alternatives)["results"]
        best=ranked[0]["score"]
        winners=[]
        for r in ranked:
            a=aggregate[r["name"]]
            regret=best-r["score"]
            a["scores"].append(r["score"]);a["regrets"].append(regret)
            if math.isclose(regret,0,abs_tol=1e-9):
                a["wins"]+=1;winners.append(r["name"])
        reports.append({"name":s["name"],"winners":winners,"ranking":ranked})
    robustness=[{"name":n,"worst_score":min(a["scores"]),"best_score":max(a["scores"]),"max_regret":max(a["regrets"]),"scenario_wins":a["wins"]} for n,a in aggregate.items()]
    robustness.sort(key=lambda r:(r["max_regret"],-r["worst_score"],r["name"]))
    return {"base":base,"scenarios":reports,"robustness":robustness,"method":"minimax_regret","probabilities_assumed":False,"decision_approved":False}
