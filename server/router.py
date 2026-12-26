"""Deterministic role suggestion; no external classifier or model download."""
import re
import unicodedata
from . import fleet

RULES={
    "coding":("python","javascript","typescript","sql","debug","compiler","fonction","script","code source","api","powerapps"),
    "review":("audit","verifier","verification","vulnerabilite","conformite","relire","fact check","security review"),
    "reasoning":("comparer","comparaison","calculer","strategie","raisonnement","analyse","optimiser","scenario","demonstration"),
    "writing":("rediger","reformuler","courriel","lettre","article","communique","discours","traduire","synthese"),
}

def choose(prompt,requested="auto"):
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>12000:
        raise ValueError("Invalid prompt")
    if requested!="auto":
        return {"role":requested,"model":fleet.model_for(requested),"method":"manual","matches":[]}
    normalized="".join(c for c in unicodedata.normalize("NFKD",prompt.casefold()) if not unicodedata.combining(c))
    hits={role:[term for term in terms if re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",normalized)] for role,terms in RULES.items()}
    role=max(hits,key=lambda r:len(hits[r]))
    if not hits[role]: role="general"
    return {"role":role,"model":fleet.model_for(role),"method":"keyword_heuristic","matches":hits.get(role,[])}
