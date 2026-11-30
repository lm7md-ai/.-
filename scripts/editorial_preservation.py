"""Lossless normalization and stable proposal identity for the v1 wire format."""
from copy import deepcopy
import hashlib
import re

GROUPS=("improvements","spinoffs","religious")
ID=re.compile(r"p[0-9a-f]{24}$")

def normalize_entry(ident, entry):
    e=deepcopy(entry)
    if "alternatives" in e:
        v=e["alternatives"]
        if isinstance(v,str): v=[v]
        if not isinstance(v,list): raise ValueError("invalid alternatives")
        e["alternatives"]=[{"text":x} if isinstance(x,str) else x for x in v]
        if not all(isinstance(x,dict) and x for x in e["alternatives"]): raise ValueError("invalid alternative")
    if "license" in e:
        if isinstance(e["license"],str): e["license"]={"text":e["license"]}
        if not isinstance(e["license"],dict) or not e["license"]: raise ValueError("invalid license")
    if "testEvidence" in e:
        if isinstance(e["testEvidence"],str): e["testEvidence"]=[e["testEvidence"]]
        if not isinstance(e["testEvidence"],list) or not all(isinstance(x,str) and x.strip() for x in e["testEvidence"]): raise ValueError("invalid testEvidence")
    for group in GROUPS:
        if group not in e: continue
        used=set()
        for i,p in enumerate(e[group]):
            pid=p.get("proposalId") or ("p"+hashlib.sha256((ident+"\0"+group+"\0"+p["title"]).encode()).hexdigest()[:24])
            if not isinstance(pid,str) or not ID.fullmatch(pid) or pid in used: raise ValueError("invalid or duplicate proposal ID")
            used.add(pid)
            p["proposalId"]=pid
            aliases=p.get("aliases",[])
            if not isinstance(aliases,list) or not all(isinstance(x,str) for x in aliases): raise ValueError("invalid proposal aliases")
            expected=[f"proposal:{ident}:{group}:{i}"]
            if group=="spinoffs": expected.append(f"idea:{ident}:{i}")
            if group=="religious": expected.append(f"religious:{ident}:{i}")
            # The old positional identities never move; reject conflicting aliases.
            if any(a not in expected for a in aliases): raise ValueError("proposal position/alias conflict")
            p["aliases"]=list(dict.fromkeys(aliases+expected))
    return e

def normalize_document(doc):
    result=deepcopy(doc)
    result["items"]={ident:normalize_entry(ident,e) for ident,e in doc["items"].items()}
    return result

def union(old,new):
    result=deepcopy(old)
    for value in new:
        if value not in result: result.append(deepcopy(value))
    return result

def merge_entry(ident, old, new):
    from datetime import datetime
    if old["url"]!=new["url"]: raise ValueError(f"{ident}: existing editorial URL differs; preserve archive and review identity")
    # Normalize old first; incoming proposals must be matched before assigning positional aliases.
    old=normalize_entry(ident,old)
    bare={k:v for k,v in new.items() if k not in GROUPS}
    incoming=normalize_entry(ident,bare)
    stamp=lambda e: datetime.fromisoformat(e["reviewedAt"].replace("Z","+00:00"))
    newer=stamp(incoming)>stamp(old)
    same=stamp(incoming)==stamp(old)
    out=deepcopy(old)
    for k,v in incoming.items():
        if k not in out: out[k]=deepcopy(v); continue
        if out[k]==v: continue
        if k in ("sources","alternatives","testEvidence"):
            out[k]=union(out[k],v)
        elif isinstance(out[k],dict) and isinstance(v,dict):
            for field,value in v.items():
                if field not in out[k] or newer: out[k][field]=deepcopy(value)
                elif same and out[k][field]!=value: raise ValueError(f"{ident}: equal-time conflict {k}.{field}")
        elif isinstance(out[k],list) and isinstance(v,list) and k!="nextSteps":
            out[k]=union(out[k],v)
        elif newer:
            out[k]=deepcopy(v)
        elif same:
            raise ValueError(f"{ident}: equal-time conflict {k}")
    # Preserve stronger historical test evidence without falsely promoting a new review.
    # All older claims remain available in Git and immutable incoming archives.
    for group in GROUPS:
        if group not in new: continue
        dest=out.setdefault(group,[])
        for incoming_idea in new[group]:
            pid=incoming_idea.get("proposalId")
            matches=[i for i,p in enumerate(dest) if (pid and p["proposalId"]==pid) or p["title"]==incoming_idea["title"]]
            if len(matches)>1: raise ValueError("ambiguous proposal identity")
            if matches:
                p=dest[matches[0]]
                if pid and pid!=p["proposalId"]: raise ValueError("proposal identity conflict")
                if "aliases" in incoming_idea and not set(incoming_idea["aliases"])<=set(p["aliases"]): raise ValueError("proposal alias conflict")
                for k,v in incoming_idea.items():
                    if k in ("proposalId","aliases"): continue
                    if k=="sources": p[k]=union(p[k],v)
                    elif k not in p or newer: p[k]=deepcopy(v)
                    elif same and p[k]!=v: raise ValueError("equal-time proposal conflict")
            else:
                if len(dest)>=10: raise ValueError("proposal capacity reached; never truncate existing ideas")
                dest.append(deepcopy(incoming_idea))
    return normalize_entry(ident,out)
