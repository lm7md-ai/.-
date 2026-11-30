#!/usr/bin/env python3
"""Persistent per-task checkpoints; commits to draft branches provide durability."""
import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
STATES={"prepared","blocked","retry","validated","merged","imported","deployed"}
NEXT={"prepared":{"blocked","retry","validated"},"blocked":{"retry"},"retry":{"prepared","blocked","validated"},"validated":{"retry","merged"},"merged":{"retry","imported"},"imported":{"retry","deployed"},"deployed":set()}

def update(doc, key, state, sha, evidence):
    if not re.fullmatch(r"[0-9a-f]{40}",sha) or not evidence.strip() or state not in STATES:
        raise ValueError("checkpoint requires pinned SHA, state and evidence")
    units=doc["units"]
    ident=hashlib.sha256(key.encode()).hexdigest()
    prior=units.get(ident)
    if prior:
        if (prior["state"],prior["sha"],prior["evidence"])==(state,sha,evidence):
            return doc
        if state not in NEXT[prior["state"]]:
            raise ValueError("invalid checkpoint transition")
        if state in ("merged","imported","deployed") and prior["state"] not in ("validated","merged","imported"):
            raise ValueError("publication evidence required")
    elif state!="prepared":
        raise ValueError("new unit must be prepared")
    event={"state":state,"sha":sha,"evidence":evidence,"utc":dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    history=(prior or {}).get("history",[])+[event]
    units[ident]={"key":key,**event,"attempts":sum(x["state"]=="retry" for x in history),"history":history}
    return doc

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("task",choices=["NABD-task-"+x for x in ("00","10","20","30","40")])
    p.add_argument("key",help="stable workstream:original ID/URL or batch identity")
    p.add_argument("state",choices=sorted(STATES));p.add_argument("sha");p.add_argument("evidence")
    a=p.parse_args()
    path=ROOT/"editorial/work-queue"/(a.task+".json")
    doc=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"version":1,"units":{}}
    update(doc,a.key,a.state,a.sha,a.evidence)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp");temp.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");temp.replace(path)

if __name__=="__main__":
    try: main()
    except (ValueError, KeyError, OSError) as exc: raise SystemExit(str(exc))
